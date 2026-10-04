import numpy as np
import matplotlib.pyplot as plt
import traci
import os
import sys

if 'SUMO_HOME' in os.environ:
    tools = os.path.join(os.environ['SUMO_HOME'], 'tools')
    sys.path.append(tools)
else:
    sys.exit("Por favor, declare a variável de ambiente 'SUMO_HOME'")

CONFIG_FILE = "simulacao.sumocfg"
SUMO_BINARY = "sumo"
NUM_RODADAS = 5
TLS_ID = "13108012074"

def executar_simulacao(tipo_controle, seed):
    sumoCmd = [SUMO_BINARY, "-c", CONFIG_FILE, "--seed", str(seed), "--no-step-log", "true"]
    traci.start(sumoCmd)
    
    tempos = []
    filas_total = []
    step = 0
    
    # Parâmetros otimizados para o controle adaptativo forte
    MIN_GREEN = 10
    MAX_GREEN = 55  # Teto maior para escoar fluxos pesados
    tempo_verde_atual = 0
    ciclo_fixo_verde = 30
    tempo_na_fase = 0
    
    # Pega as pistas controladas pelo semáforo para métrica global
    try:
        controlled_lanes = traci.trafficlight.getControlledLanes(TLS_ID)
        controlled_edges = list(set([lane.split('_')[0] for lane in controlled_lanes]))
    except:
        controlled_edges = ["302666739#4"]

    while traci.simulation.getMinExpectedNumber() > 0 and step < 8000:
        traci.simulationStep()
        
        try:
            fila_atual = sum(traci.edge.getLastStepHaltingNumber(e) for e in controlled_edges)
        except:
            fila_atual = 0
            
        try:
            fase_atual = traci.trafficlight.getPhase(TLS_ID)
            
            if tipo_controle == "fixo":
                tempo_na_fase += 1
                if fase_atual == 0 and tempo_na_fase >= ciclo_fixo_verde:
                    proxima_fase = (fase_atual + 1) % len(traci.trafficlight.getCompleteRedYellowGreenDefinition(TLS_ID)[0].phases)
                    traci.trafficlight.setPhase(TLS_ID, proxima_fase)
                    tempo_na_fase = 0
                    
            elif tipo_controle == "adaptativo":
                if fase_atual == 0:
                    tempo_verde_atual += 1
                    # Otimização Forte: Se a fila zerou, corta imediatamente o verde para liberar a rede
                    if fila_atual == 0 and tempo_verde_atual >= MIN_GREEN:
                        traci.trafficlight.setPhaseDuration(TLS_ID, 1)
                    # Se há fila acumulando, estende o verde de forma proporcional à gravidade da fila
                    elif fila_atual > 3 and tempo_verde_atual < MAX_GREEN:
                        extensao = min(15, int(fila_atual * 1.5)) # Estende proporcionalmente ao tamanho da fila
                        duracao = traci.trafficlight.getPhaseDuration(TLS_ID)
                        traci.trafficlight.setPhaseDuration(TLS_ID, duracao + extensao)
                else:
                    tempo_verde_atual = 0
        except:
            pass
            
        tempos.append(step)
        filas_total.append(fila_atual)
        step += 1
        
    traci.close()
    return tempos, filas_total

print("=== INICIANDO AVALIAÇÃO COMPARATIVA (OTIMIZADA POR RODADA) ===")

tempos_ref = None
dados_fixo = []
dados_adaptativo = []

# --- EXECUTAR CENÁRIO FIXO ---
print("\n--- Executando Cenário Fixo ---")
for i in range(NUM_RODADAS):
    seed = 42 + i
    t, f = executar_simulacao("fixo", seed)
    if tempos_ref is None:
        tempos_ref = t
    dados_fixo.append(f)
    media_r = np.mean(f)
    pico_r = np.max(f)
    print(f"Rodada {i+1} (Fixo)      -> Média: {media_r:.2f} veic/seg | Pico: {pico_r:.1f} veic")

# --- EXECUTAR CENÁRIO ADAPTATIVO OTIMIZADO ---
print("\n--- Executando Cenário Adaptativo Otimizado ---")
for i in range(NUM_RODADAS):
    seed = 42 + i
    t, f = executar_simulacao("adaptativo", seed)
    dados_adaptativo.append(f)
    media_r = np.mean(f)
    pico_r = np.max(f)
    print(f"Rodada {i+1} (Adaptativo) -> Média: {media_r:.2f} veic/seg | Pico: {pico_r:.1f} veic")

tamanho_min = min(len(tempos_ref), min(len(f) for f in dados_fixo), min(len(f) for f in dados_adaptativo))
tempos_ref = tempos_ref[:tamanho_min]

arr_fixo = np.array([f[:tamanho_min] for f in dados_fixo])
arr_adaptativo = np.array([f[:tamanho_min] for f in dados_adaptativo])

media_fixo = np.mean(arr_fixo, axis=0)
media_adaptativo = np.mean(arr_adaptativo, axis=0)

def suavizar(dados, janela=40):
    box = np.ones(janela)/janela
    return np.convolve(dados, box, mode='same')

media_fixo_suave = suavizar(media_fixo)
media_adapt_suave = suavizar(media_adaptativo)

print("\n================ RESULTADOS CONSOLIDADOS FINAIS ================")
print(f"Média Geral (Fixo):      {np.mean(media_fixo):.2f} veículos/seg")
print(f"Média Geral (Adaptativo): {np.mean(media_adaptativo):.2f} veículos/seg")
print(f"Pico Máximo Geral (Fixo):            {np.max(media_fixo):.1f} veículos")
print(f"Pico Máximo Geral (Adaptativo):       {np.max(media_adaptativo):.1f} veículos")
print("=================================================================\n")

# --- PLOTAGEM ---
plt.figure(figsize=(11, 6))
plt.plot(tempos_ref, media_fixo_suave, label="Tempo Fixo (Baseline)", color="red", linewidth=2, linestyle="--")
plt.plot(tempos_ref, media_adapt_suave, label="Controle Adaptativo Otimizado (Proposta)", color="blue", linewidth=2)

plt.xlabel("Tempo de Simulação (segundos)", fontsize=12)
plt.ylabel("Número Médio de Veículos Parados (Fila)", fontsize=12)
plt.title("Comparativo de Desempenho: Fixo vs. Adaptativo Otimizado", fontsize=14, fontweight='bold')
plt.legend(loc="upper right", fontsize=11)
plt.grid(True, linestyle=":", alpha=0.7)
plt.tight_layout()
plt.savefig("comparativo_fixo_vs_adaptativo.png", dpi=300)
print("Gráfico comparativo consolidado salvo como 'comparativo_fixo_vs_adaptativo.png'!")
plt.show()