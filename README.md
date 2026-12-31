# 🚦 Smart Cities | Adaptive Traffic Signal Control

### Simulação e otimização inteligente do fluxo de veículos em cruzamentos urbanos utilizando algoritmos adaptativos.

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![SUMO](https://img.shields.io/badge/SUMO-Traffic%20Simulation-00A98F?style=for-the-badge)
![TraCI](https://img.shields.io/badge/TraCI-API-orange?style=for-the-badge)
![Smart Cities](https://img.shields.io/badge/Smart%20Cities-Urban%20Mobility-blue?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

---

## 🌆 Sobre o projeto

Como a tecnologia pode ajudar a melhorar a mobilidade urbana?

Este projeto investiga essa questão por meio do desenvolvimento e da comparação de algoritmos inteligentes para controle semafórico, utilizando simulação computacional para avaliar diferentes estratégias de gerenciamento do tráfego.

O estudo tem como cenário o cruzamento da **Avenida Integração (BR-116) com as avenidas Brumado e Régis Pacheco**, em Vitória da Conquista – BA, um importante ponto de conexão entre o tráfego rodoviário e o fluxo urbano.

A proposta é avaliar como diferentes estratégias de controle podem reduzir o congestionamento, melhorar a distribuição do tempo dos semáforos e considerar as particularidades de uma frota composta por veículos leves e pesados.

O projeto utiliza **Python, SUMO e TraCI** para construir um ambiente de microssimulação com controle semafórico automatizado em tempo real.

## 🎯 Objetivos

- Modelar um cruzamento urbano real em um ambiente de simulação.
- Desenvolver algoritmos para controle semafórico automatizado.
- Comparar estratégias tradicionais e adaptativas de gerenciamento de tráfego.
- Considerar a influência de veículos pesados na formação de filas.
- Avaliar indicadores de desempenho e congestionamento.
- Investigar o potencial de sistemas inteligentes na mobilidade urbana.

## 🧠 Estratégias de controle implementadas

Foram desenvolvidas e comparadas três estratégias de controle semafórico:

### 1. Controle por tempo fixo (Baseline)

Utiliza ciclos predefinidos de abertura e fechamento dos semáforos, independentemente das condições instantâneas do tráfego.

- Ciclo de referência com 26 segundos de verde e 4 segundos de amarelo por sentido.
- Não considera o tamanho das filas em tempo real.
- Serve como cenário de referência para os demais experimentos.

### 2. Controle adaptativo baseado em filas

Monitora continuamente a quantidade de veículos parados em cada aproximação do cruzamento.

- Identifica qual via apresenta maior demanda.
- Ajusta a duração do sinal verde conforme o comportamento das filas.
- Trabalha com tempo mínimo de 15 segundos e máximo de 40 segundos.
- Utiliza uma margem de 2 veículos para evitar mudanças excessivas de fase.

### 3. Controle adaptativo baseado em pressão (PCU / Max-Pressure)

Implementa uma estratégia inspirada no algoritmo Max-Pressure, considerando não apenas a quantidade de veículos, mas também o impacto de cada categoria na ocupação viária.

A metodologia utiliza Passenger Car Unit (PCU), uma unidade de equivalência que permite representar o impacto relativo dos diferentes tipos de veículos:

| Categoria | Peso PCU |
|---|---:|
| Carros de passeio | 1,0 |
| Caminhões | 2,5 |

Além disso, o algoritmo considera a diferença entre a demanda nas vias de entrada e a ocupação das vias de saída, buscando evitar o acúmulo de veículos em trechos já saturados.

Essa abordagem permite que o sistema tome decisões considerando tanto a demanda atual quanto as condições do fluxo à frente.

## ⚙️ Tecnologias utilizadas

| Tecnologia | Aplicação |
|---|---|
| Python | Implementação dos algoritmos e lógica de controle |
| SUMO | Microssimulação do tráfego urbano |
| TraCI | Comunicação e controle da simulação em tempo real |
| OpenStreetMap | Base para modelagem da infraestrutura viária |
| Matplotlib | Visualização e análise dos resultados |
| CSV | Armazenamento das métricas dos experimentos |

## 🏗️ Arquitetura da solução

A solução utiliza uma arquitetura de controle em malha fechada (Closed-Loop Control).

O processo funciona da seguinte maneira:

1. **Simulação:** o SUMO executa a movimentação dos veículos no cruzamento.
2. **Monitoramento:** o TraCI coleta informações sobre veículos, filas e condições das vias.
3. **Processamento:** os algoritmos em Python analisam os dados coletados.
4. **Decisão:** o controlador determina se a fase semafórica deve ser mantida ou alterada.
5. **Atuação:** a decisão é enviada ao SUMO por meio do TraCI.
6. **Avaliação:** os indicadores são registrados para análise comparativa.

Esse ciclo é executado continuamente durante os experimentos.

## 📊 Resultados e análise

Os experimentos foram executados durante uma janela de simulação de **3.600 segundos (1 hora)**, com passo de atualização de 1 segundo e semente aleatória padronizada (42).

A frota simulada considera 25% de caminhões, permitindo avaliar o comportamento do cruzamento diante de uma demanda intermodal.

### Comparação dos resultados

| Indicador | Tempo fixo | Pressão PCU | Filas |
|---|---:|---:|---:|
| Fila média total (veículos) | 19,94 | 20,66 | 24,91 |
| Fila média total (PCU) | 28,65 | **27,98** | 32,89 |
| Maior fila observada (veículos) | 36 | 37 | 38 |
| Fila final (veículos) | 36 | 33 | **29** |
| Fila final (PCU) | 49,50 | 39,00 | **36,50** |

### Principais descobertas

**🏆 Melhor equilíbrio em PCU: controle por pressão**

O algoritmo adaptativo baseado em pressão apresentou a menor fila média ponderada de toda a simulação, com 27,98 PCU, contra 28,65 PCU no controle fixo.

Também reduziu em aproximadamente **21,2% a fila residual final**, em comparação ao cenário de referência.

**🚦 Redução da fila final: controle adaptativo por filas**

A estratégia baseada em filas apresentou o menor congestionamento residual ao final da simulação, com 36,50 PCU, representando uma redução de aproximadamente **26,3% em relação ao controle fixo**.

**📌 Um resultado importante:**

O controle por tempo fixo apresentou a menor média de veículos na contagem bruta, mas terminou a simulação com a maior fila residual.

Isso demonstra que avaliar apenas a quantidade média de veículos pode esconder diferenças importantes no comportamento do congestionamento.

### Visualização dos experimentos

Os gráficos abaixo apresentam o comportamento das filas, a ocupação ponderada em PCU e a evolução da pressão calculada pelos controladores.

**Controle adaptativo por pressão (PCU)**

![Análise estatística PCU](estatistico_cenario_pcu.png)

![Filas ponderadas em PCU](grafico_pcu_pcu.png)

![Pressão por aproximação](grafico_pressao_pcu.png)

**Comparação entre as estratégias**

![Comparação de filas por estratégia](grafico_pcu_filas.png)

## 📁 Estrutura do repositório

```text
Cidades_Inteligentes_Gipar/
│
├── base_controle.py
├── controle_fixo.py
├── controle_filas.py
├── controle_pcu_max_pressure.py
│
├── simulacao.sumocfg
├── cruzamento.net.xml
├── cruzamento-semaforo1.xml
├── map.osm
├── rotas.rou.xml
├── trips.trips.xml
├── info_viagens.xml
├── veiculos.add.xml
├── resumo_dados.xml
│
├── metricas_fixo.csv
├── metricas_filas.csv
├── metricas_pcu_max_pressure.csv
│
└── gráficos e relatórios estatísticos (.png)
```

## 🚀 Como executar o projeto

### 1. Pré-requisitos

Antes de executar os experimentos, é necessário ter:

- Python 3 instalado.
- [SUMO (Simulation of Urban MObility)](https://sumo.dlr.de/docs/Installing/index.html).
- TraCI, disponibilizado nas ferramentas do SUMO.
- Matplotlib para geração dos gráficos.

Instale o Matplotlib:

```bash
python -m pip install matplotlib
```

Configure a variável de ambiente `SUMO_HOME` apontando para o diretório de instalação do SUMO e disponibilize a pasta `tools` do SUMO no caminho de importação do Python.

### 2. Clone o repositório

```bash
git clone https://github.com/ijoaom/Cidades_Inteligentes_Gipar.git

cd Cidades_Inteligentes_Gipar
```

### 3. Execute os experimentos

**Controle por tempo fixo:**

```bash
python base_controle.py fixo
```

**Controle adaptativo por filas:**

```bash
python base_controle.py filas
```

**Controle adaptativo por pressão PCU:**

```bash
python base_controle.py pcu
```

Os experimentos utilizam a semente 42 por padrão. Também é possível informar outra semente como segundo argumento.

```bash
python base_controle.py pcu 42
```

Ao final da execução, o sistema gera arquivos CSV com as métricas coletadas e gráficos para análise dos resultados.

> Observação: a execução utiliza o SUMO-GUI por padrão. É possível configurar outro binário por meio da variável `SUMO_BINARY`.

## 🔬 Trabalhos futuros

O projeto abre possibilidades para novas pesquisas e evoluções, como:

- Coordenação inteligente de múltiplos cruzamentos.
- Validação estatística com diferentes sementes e cenários de demanda.
- Implementação de estratégias baseadas em Reinforcement Learning.
- Integração com dados de telemetria e comunicação Vehicle-to-Infrastructure (V2I).
- Avaliação de diferentes composições de frota e condições de saturação.

## 🌍 Aplicação em Smart Cities

A mobilidade urbana é um dos principais desafios das cidades em crescimento.

A utilização de algoritmos adaptativos e sistemas ciberfísicos demonstra como dados, automação e simulação computacional podem contribuir para decisões mais inteligentes na infraestrutura urbana.

Este projeto explora justamente essa integração, investigando alternativas para tornar o gerenciamento do tráfego mais eficiente sem depender exclusivamente de intervenções físicas na malha viária.

## 👥 Autores e Orientadores

### Autores principais
- **Ana Luiza Silva Vasconcelos** — Estudante de Sistemas de Informação, IFBA.
- **João Manoel Oliveira da Silva** — Estudante de Sistemas de Informação, IFBA.

### Professores orientadores
- **Luis Alves Correia Filho** — GIPAR – IFBA.
- **José Alberto Diaz Amando** — GIPAR – IFBA.
- **Crescêncio Rodrigues Lima Neto** — GIPAR – IFBA.
- **Cléia Santos Libarino** — GIPAR – IFBA.
- **João Erivando Soares Marques** — GIPAR – IFBA.
- **Kenedy Marconi Geraldo dos Santos** — GIPAR – IFBA.

**Instituição:** Instituto Federal da Bahia (IFBA).

📍 Vitória da Conquista – Bahia, Brasil.
---

## 📄 Licença

Este projeto está sob a licença MIT. Consulte o arquivo [LICENSE](LICENSE) para mais informações.
