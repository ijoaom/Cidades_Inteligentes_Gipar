import os
import sys
import traci
import matplotlib.pyplot as plt

if 'SUMO_HOME' in os.environ:
    tools = os.path.join(os.environ['SUMO_HOME'], 'tools')
    sys.path.append(tools)
else:
    sys.exit("Declare a variável 'SUMO_HOME'")

SUMO_BINARY = "sumo-gui"
CONFIG_FILE = "simulacao.sumocfg"

# Mantenha os mesmos IDs que você usou no script adaptativo
TLS_ID = "259388725" 
EDGES_BR116 = ["302666739#4"]
EDGES_ARTERIAL = ["302666743#2"]



# Tempos Rígidos (Tempo Fixo)
GREEN_FIXED = 60 # 60 segundos fixos para cada via
YELLOW_TIME = 3
STEP_TIME = 1.0

def get_queue_length(edge_list):
    total_queue = 0
    for edge_id in edge_list:
        total_queue += traci.edge.getLastStepHaltingNumber(edge_id)
    return total_queue

def run_simulation():
    traci.start([SUMO_BINARY, "-c", CONFIG_FILE])
    
    step = 0
    current_phase = 0
    time_in_phase = 0

    metrics = {
        "time": [],
        "queue_br116": [],
        "queue_arterial": []
    }

    while traci.simulation.getMinExpectedNumber() > 0:
        traci.simulationStep()
        time_in_phase += STEP_TIME
        step += 1

        # Apenas registra os dados da fila (não usa para tomar decisão)
        queue_br = get_queue_length(EDGES_BR116)
        queue_art = get_queue_length(EDGES_ARTERIAL)

        metrics["time"].append(step)
        metrics["queue_br116"].append(queue_br)
        metrics["queue_arterial"].append(queue_art)

        # Lógica de Tempo Fixo: Troca strictly quando atinge o tempo limite
        if current_phase == 0: # Verde BR-116
            if time_in_phase >= GREEN_FIXED:
                traci.trafficlight.setPhase(TLS_ID, 1)
                current_phase = 1
                time_in_phase = 0

        elif current_phase == 1: # Amarelo
            if time_in_phase >= YELLOW_TIME:
                traci.trafficlight.setPhase(TLS_ID, 2)
                current_phase = 2
                time_in_phase = 0

        elif current_phase == 2: # Verde Via Secundária
            if time_in_phase >= GREEN_FIXED:
                traci.trafficlight.setPhase(TLS_ID, 3)
                current_phase = 3
                time_in_phase = 0

        elif current_phase == 3: # Amarelo
            if time_in_phase >= YELLOW_TIME:
                traci.trafficlight.setPhase(TLS_ID, 0)
                current_phase = 0
                time_in_phase = 0

    traci.close()
    return metrics

def plot_results(metrics):
    plt.figure(figsize=(10, 5))
    plt.plot(metrics["time"], metrics["queue_br116"], label="Fila BR-116 (Tempo Fixo)", color="red")
    plt.plot(metrics["time"], metrics["queue_arterial"], label="Fila Via Secundária (Tempo Fixo)", color="purple")
    
    plt.xlabel("Tempo de Simulação (segundos)")
    plt.ylabel("Número de Veículos Parados")
    plt.title("Tamanho das Filas - Cenário Baseline (Tempo Fixo)")
    plt.legend()
    plt.grid(True)
    plt.show()

if __name__ == "__main__":
    data = run_simulation()
    plot_results(data)