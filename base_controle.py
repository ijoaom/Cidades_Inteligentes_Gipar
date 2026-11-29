# Funções comuns aos três experimentos.
# Requer SUMO instalado e o pacote TraCI disponível no SUMO_HOME.

import os
import sys
import csv
import statistics

if "SUMO_HOME" in os.environ:
    sys.path.append(os.path.join(os.environ["SUMO_HOME"], "tools"))

try:
    import traci
except ImportError as exc:
    raise SystemExit(
        "Não foi possível importar o TraCI. Verifique a instalação do SUMO "
        "e a variável SUMO_HOME."
    ) from exc

TLS_ID = "259388725"

# Aproximações que alimentam o cruzamento controlado pelo TLS_ID.
# Incluímos o trecho imediatamente anterior e o trecho junto à linha de retenção.
EDGES_BR116 = ("302666739#3", "302666739#4")
EDGES_TRANSVERSAL = ("671109817#6", "23921882")

# Fases confirmadas no cruzamento.net.xml:
# 0 = verde BR-116; 1 = amarelo BR-116;
# 2 = verde transversal; 3 = amarelo transversal.
FASE_VERDE_BR = 0
FASE_AMARELO_BR = 1
FASE_VERDE_TRANSVERSAL = 2
FASE_AMARELO_TRANSVERSAL = 3

TEMPO_AMARELO = 4
TEMPO_VERDE_MIN = 15
# Janela experimental de 3600 s (1 h); ciclo fixo: 26 s verde + 4 s amarelo por sentido.
TEMPO_EXPERIMENTO = 3600.0
TEMPO_VERDE_FIXO = 26.0
TEMPO_VERDE_MAX = 40.0
MARGEM_FILA = 2
MARGEM_PRESSAO = 2.0

PCU_CARRO = 1.0
PCU_CAMINHAO = 2.5
FRACAO_CAMINHOES = 0.25
PASSO = 1.0
SUMO_BINARY = os.environ.get("SUMO_BINARY", "sumo-gui")
CONFIG_FILE = "simulacao.sumocfg"


def pcu_veiculo(veiculo_id):
    """Retorna o peso PCU do veículo conforme o tipo definido no SUMO."""
    try:
        tipo = traci.vehicle.getTypeID(veiculo_id)
    except traci.TraCIException:
        return PCU_CARRO
    return PCU_CAMINHAO if tipo == "caminhao" else PCU_CARRO


def veiculos_parados_nas_arestas(arestas):
    """Lista IDs únicos de veículos parados nas arestas informadas."""
    encontrados = set()
    for aresta in arestas:
        try:
            ids = traci.edge.getLastStepVehicleIDs(aresta)
        except traci.TraCIException:
            continue
        for vid in ids:
            try:
                if traci.vehicle.getSpeed(vid) <= 0.1:
                    encontrados.add(vid)
            except traci.TraCIException:
                pass
    return encontrados


def tamanho_fila(arestas):
    """Quantidade de veículos parados, sem ponderação por tamanho."""
    return len(veiculos_parados_nas_arestas(arestas))


def fila_pcu(arestas):
    """Soma PCU dos veículos parados nas arestas."""
    return sum(pcu_veiculo(v) for v in veiculos_parados_nas_arestas(arestas))


def classificar_caminhoes():
    """
    Converte em caminhões 25% dos veículos que passam por uma das duas
    aproximações do cruzamento. A seleção é determinística pelo ID:
    a mesma demanda produz a mesma frota em todos os cenários/sementes.
    """
    for vid in traci.vehicle.getIDList():
        if vid in classificar_caminhoes.ja_classificados:
            continue
        try:
            rota = traci.vehicle.getRoute(vid)
            passa_cruzamento = (
                "302666739#4" in rota or "23921882" in rota
            )
            if passa_cruzamento:
                try:
                    numero = int(vid)
                except ValueError:
                    numero = sum(ord(ch) for ch in vid)
                if numero % 4 == 0:
                    traci.vehicle.setType(vid, "caminhao")
            classificar_caminhoes.ja_classificados.add(vid)
        except traci.TraCIException:
            continue


classificar_caminhoes.ja_classificados = set()


def definir_fase(fase, duracao_restante=100000):
    """Define a fase no semáforo e fixa duração longa nas fases verdes."""
    traci.trafficlight.setPhase(TLS_ID, fase)
    if fase in (FASE_VERDE_BR, FASE_VERDE_TRANSVERSAL):
        traci.trafficlight.setPhaseDuration(TLS_ID, duracao_restante)


def pressao_movimento(entrada, saida):
    """
    Pressão aproximada de um movimento: PCU em fila na entrada menos
    PCU em fila na saída. A fila de entrada é restrita aos veículos cuja
    próxima aresta na rota é a saída informada.
    """
    q_entrada = 0.0
    try:
        ids_entrada = traci.edge.getLastStepVehicleIDs(entrada)
    except traci.TraCIException:
        ids_entrada = []

    for vid in ids_entrada:
        try:
            if traci.vehicle.getSpeed(vid) > 0.1:
                continue
            rota = traci.vehicle.getRoute(vid)
            indice = traci.vehicle.getRouteIndex(vid)
            if indice + 1 < len(rota) and rota[indice + 1] == saida:
                q_entrada += pcu_veiculo(vid)
        except traci.TraCIException:
            pass

    q_saida = 0.0
    try:
        ids_saida = traci.edge.getLastStepVehicleIDs(saida)
    except traci.TraCIException:
        ids_saida = []

    for vid in ids_saida:
        try:
            if traci.vehicle.getSpeed(vid) <= 0.1:
                q_saida += pcu_veiculo(vid)
        except traci.TraCIException:
            pass

    return q_entrada - q_saida


def pressao_br116():
    # Três faixas seguem para 302666739#5; uma conexão segue para 1425954825.
    return (
        3.0 * pressao_movimento("302666739#4", "302666739#5")
        + pressao_movimento("302666739#4", "1425954825")
    )


def pressao_transversal():
    # Uma conexão segue para 302666739#5; duas seguem para 1425954825.
    return (
        pressao_movimento("23921882", "302666739#5")
        + 2.0 * pressao_movimento("23921882", "1425954825")
    )


def gerar_relatorio_e_graficos(nome_csv, tipo_controle):
    """Imprime indicadores finais e salva gráficos do experimento."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("\nNão foi possível gerar os gráficos. Instale com: python -m pip install matplotlib")
        return

    with open(nome_csv, newline="", encoding="utf-8") as arquivo:
        dados = list(csv.DictReader(arquivo))
    if not dados:
        print("Arquivo de métricas vazio; não há resultados para resumir.")
        return

    tempo = [float(r["tempo_s"]) for r in dados]
    br = [int(r["fila_br116_veiculos"]) for r in dados]
    transversal = [int(r["fila_transversal_veiculos"]) for r in dados]
    br_pcu = [float(r["fila_br116_pcu"]) for r in dados]
    transversal_pcu = [float(r["fila_transversal_pcu"]) for r in dados]
    p_br = [float(r["pressao_br116"]) for r in dados]
    p_transversal = [float(r["pressao_transversal"]) for r in dados]
    total = [a + b for a, b in zip(br, transversal)]
    total_pcu = [a + b for a, b in zip(br_pcu, transversal_pcu)]

    media_fila = statistics.mean(total)
    desvio_fila = statistics.stdev(total) if len(total) > 1 else 0.0

    print("\n" + "=" * 58)
    print(f"RESULTADO FINAL — CONTROLE {tipo_controle.upper()}")
    print("=" * 58)
    print(f"Tempo simulado:                 {tempo[-1]:.1f} s")
    print(f"Média da fila BR-116:           {statistics.mean(br):.2f} veículos")
    print(f"Média da fila transversal:      {statistics.mean(transversal):.2f} veículos")
    print(f"Média da fila total:            {media_fila:.2f} veículos")
    print(f"Desvio padrão da fila total:    {desvio_fila:.2f} veículos")
    print(f"Maior fila total observada:     {max(total)} veículos")
    print(f"Fila total no último instante:  {total[-1]} veículos")
    print(f"Média da fila total em PCU:     {statistics.mean(total_pcu):.2f} PCU")
    print(f"Fila PCU final:                 {total_pcu[-1]:.2f} PCU")
    print("=" * 58)

    sufixo = tipo_controle.lower()
    graficos = [
        ("filas", [br, transversal, total], ["BR-116", "Via transversal", "Total"],
         "Veículos parados", f"Filas por aproximação — controle {sufixo}"),
        ("pcu", [br_pcu, transversal_pcu, total_pcu], ["BR-116", "Via transversal", "Total"],
         "Fila (PCU)", f"Filas ponderadas em PCU — controle {sufixo}"),
        ("pressao", [p_br, p_transversal], ["BR-116", "Via transversal"],
         "Pressão (PCU ponderada)", f"Pressão por aproximação — controle {sufixo}")
    ]
    arquivos_graficos = []
    for nome, series, legendas, eixo_y, titulo in graficos:
        plt.figure(figsize=(12, 5))
        for valores, legenda in zip(series, legendas):
            plt.plot(tempo, valores, label=legenda, linewidth=1.2)
        if nome == "pressao":
            plt.axhline(0, linewidth=0.8, alpha=0.6)
        plt.xlabel("Tempo de simulação (s)")
        plt.ylabel(eixo_y)
        plt.title(titulo)
        plt.grid(True, alpha=0.3)
        plt.legend()
        plt.tight_layout()
        arquivo_png = f"grafico_{nome}_{sufixo}.png"
        plt.savefig(arquivo_png, dpi=160)
        plt.close()
        arquivos_graficos.append(arquivo_png)

    # Gráfico estatístico consolidado: média móvel de 50 passos e faixa de ±1 desvio padrão.
    janela = 50
    medias_moveis = []
    desvios_moveis = []
    tempos_moveis = []
    for i in range(len(total)):
        inicio = max(0, i - janela + 1)
        trecho = total[inicio:i + 1]
        tempos_moveis.append(tempo[i])
        medias_moveis.append(statistics.mean(trecho))
        desvios_moveis.append(statistics.stdev(trecho) if len(trecho) > 1 else 0.0)

    plt.figure(figsize=(12, 5))
    inferior = [m - d for m, d in zip(medias_moveis, desvios_moveis)]
    superior = [m + d for m, d in zip(medias_moveis, desvios_moveis)]
    plt.plot(tempos_moveis, medias_moveis, label="Média móvel (50 passos)", linewidth=1.5)
    plt.fill_between(tempos_moveis, inferior, superior, alpha=0.2, label="Faixa ±1 desvio padrão")
    plt.xlabel("Tempo de simulação (s)")
    plt.ylabel("Fila total (veículos)")
    plt.title(f"Análise Estatística Consolidada — controle {sufixo}")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    grafico_estatistico = f"estatistico_cenario_{sufixo}.png"
    plt.savefig(grafico_estatistico, dpi=160)
    plt.close()
    arquivos_graficos.append(grafico_estatistico)

    print("Gráficos salvos:")
    for arquivo_png in arquivos_graficos:
        print(f"  - {arquivo_png}")


def executar(tipo_controle, semente=42, nome_saida=None):
    if nome_saida is None:
        nome_saida = f"metricas_{tipo_controle}.csv"

    classificar_caminhoes.ja_classificados.clear()
    traci.start([
        SUMO_BINARY, "-c", CONFIG_FILE,
        "--seed", str(semente),
        "--no-step-log", "true",
        "--duration-log.disable", "true"
    ])

    fase = FASE_VERDE_BR
    tempo_fase = 0.0
    definir_fase(fase)

    with open(nome_saida, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow([
            "tempo_s", "fila_br116_veiculos", "fila_transversal_veiculos",
            "fila_br116_pcu", "fila_transversal_pcu",
            "pressao_br116", "pressao_transversal"
        ])

        try:
            while (traci.simulation.getTime() < TEMPO_EXPERIMENTO
                   and traci.simulation.getMinExpectedNumber() > 0):
                traci.simulationStep()
                tempo = traci.simulation.getTime()
                tempo_fase += PASSO

                classificar_caminhoes()

                fila_br = tamanho_fila(EDGES_BR116)
                fila_tr = tamanho_fila(EDGES_TRANSVERSAL)
                pcu_br = fila_pcu(EDGES_BR116)
                pcu_tr = fila_pcu(EDGES_TRANSVERSAL)
                p_br = pressao_br116()
                p_tr = pressao_transversal()

                escritor.writerow([
                    f"{tempo:.1f}", fila_br, fila_tr,
                    f"{pcu_br:.2f}", f"{pcu_tr:.2f}",
                    f"{p_br:.2f}", f"{p_tr:.2f}"
                ])

                # As fases amarelas são sempre respeitadas por 4 segundos.
                if fase == FASE_AMARELO_BR:
                    if tempo_fase >= TEMPO_AMARELO:
                        fase = FASE_VERDE_TRANSVERSAL
                        tempo_fase = 0.0
                        definir_fase(fase)
                    continue

                if fase == FASE_AMARELO_TRANSVERSAL:
                    if tempo_fase >= TEMPO_AMARELO:
                        fase = FASE_VERDE_BR
                        tempo_fase = 0.0
                        definir_fase(fase)
                    continue

                if tipo_controle == "fixo":
                    deve_trocar = tempo_fase >= TEMPO_VERDE_FIXO

                elif tipo_controle == "filas":
                    if tempo_fase < TEMPO_VERDE_MIN:
                        deve_trocar = False
                    elif fase == FASE_VERDE_BR:
                        deve_trocar = (
                            fila_tr > fila_br + MARGEM_FILA
                            or tempo_fase >= TEMPO_VERDE_MAX
                        )
                    else:
                        deve_trocar = (
                            fila_br > fila_tr + MARGEM_FILA
                            or tempo_fase >= TEMPO_VERDE_MAX
                        )

                elif tipo_controle == "pcu":
                    if tempo_fase < TEMPO_VERDE_MIN:
                        deve_trocar = False
                    elif fase == FASE_VERDE_BR:
                        deve_trocar = (
                            p_tr > p_br + MARGEM_PRESSAO
                            or tempo_fase >= TEMPO_VERDE_MAX
                        )
                    else:
                        deve_trocar = (
                            p_br > p_tr + MARGEM_PRESSAO
                            or tempo_fase >= TEMPO_VERDE_MAX
                        )
                else:
                    raise ValueError("tipo_controle deve ser fixo, filas ou pcu")

                if deve_trocar:
                    if fase == FASE_VERDE_BR:
                        fase = FASE_AMARELO_BR
                    else:
                        fase = FASE_AMARELO_TRANSVERSAL
                    tempo_fase = 0.0
                    definir_fase(fase)

        finally:
            traci.close()

    print(f"Experimento '{tipo_controle}' concluído. Métricas: {nome_saida}")
    gerar_relatorio_e_graficos(nome_saida, tipo_controle)


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("fixo", "filas", "pcu"):
        raise SystemExit(
            "Uso: python base_controle.py [fixo|filas|pcu] [semente]"
        )
    semente = int(sys.argv[2]) if len(sys.argv) > 2 else 42
    executar(sys.argv[1], semente)