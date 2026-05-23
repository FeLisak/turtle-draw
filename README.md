# Turtle Draw

<div style="text-align: justify;">

&emsp;Este projeto lê uma imagem, extrai o contorno do objeto com uma pipeline de visão computacional feita do zero em NumPy e faz a tartaruga do turtlesim percorrer esse contorno.

## Vídeo de Apresentação do Projeto

Clique [aqui](https://youtu.be/08jo0m6crsc) para acessar o vídeo.

## Estrutura do projeto

```
turtle_draw_ponderada/
├── Dockerfile
├── docker-compose.yml
├── entrypoint.sh
├── dog.png
├── documentacao.md
└── ros2_ws/
    └── src/
        └── turtle_draw_pkg/
            ├── package.xml
            ├── setup.py
            ├── setup.cfg
            ├── resource/
            │   └── turtle_draw_pkg
            └── turtle_draw_pkg/
                ├── __init__.py
                ├── image_processor.py
                └── draw_node.py
```

## Pré-requisitos

- Docker e Docker Compose instalados
- XQuartz instalado e aberto (somente Mac): https://www.xquartz.org/

## Como executar no Mac

1. Abra o XQuartz, vá em Preferências > Segurança e marque "Allow connections from network clients". Reinicie o XQuartz após marcar essa opção.

2. No terminal, libere conexões locais:

```bash
xhost +localhost
```

3. Na pasta do projeto, suba o container:

```bash
docker compose up --build
```

&emsp;Na primeira execução o Docker vai baixar a imagem base do ROS 2 Humble, o que pode levar alguns minutos. Nas próximas execuções com mudanças apenas nos arquivos Python, use `docker compose restart` no lugar de `--build`.

## Como executar no Linux

```bash
xhost +local:docker
docker compose up --build
```

## O que acontece ao rodar

&emsp;O container sobe o turtlesim_node em background e aguarda 3 segundos para ele inicializar. Em seguida, o draw_node processa o arquivo `dog.png`: redimensiona a imagem, converte para escala de cinza, aplica blur gaussiano, segmenta o cachorro por limiar de intensidade, extrai o maior componente conectado, preenche buracos internos e extrai o contorno com 1 pixel de espessura. Os pontos do contorno são ordenados pelo algoritmo do vizinho mais próximo e mapeados para o espaço de coordenadas do turtlesim. A tartaruga percorre esses pontos, levantando a caneta nos trechos desconectados.

&emsp;As imagens de cada etapa da pipeline são salvas em `output/pipeline.png`.

</div>
