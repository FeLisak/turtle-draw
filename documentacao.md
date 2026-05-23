# Documentação Técnica: Turtle Draw

Felipe Karpovas Lisak | Robótica e Visão Computacional | Módulo 6

<div style="text-align: justify;">

## Por que Docker?

&emsp;A escolha do Docker se deu principalmente pela dificuldade de instalar o ROS 2 diretamente no Mac, que frequentemente apresenta problemas de compatibilidade. Com o container, consigo rodar o ROS 2 em um ambiente Ubuntu isolado sem precisar configurar nada no sistema da minha máquina, e qualquer pessoa consegue reproduzir o projeto independente do sistema operacional que estiver usando.

&emsp;Para que a janela do turtlesim apareça na tela mesmo rodando dentro do container, utilizei X11 forwarding com o XQuartz no Mac, que redireciona a interface gráfica do container para o monitor local. O docker-compose.yml configura a variável DISPLAY e monta o código-fonte como volume para que mudanças nos arquivos Python reflitam sem precisar reconstruir a imagem.

## Pipeline de Visão Computacional

### Pré-processamento

&emsp;A primeira etapa é redimensionar a imagem para 250 pixels na maior dimensão. Usei interpolação nearest neighbor, que para cada pixel de saída $(x_{dst}, y_{dst})$ calcula a posição correspondente na imagem original por

$$x_{src} = \left\lfloor \frac{x_{dst}}{s} \right\rfloor, \quad y_{src} = \left\lfloor \frac{y_{dst}}{s} \right\rfloor$$

e copia o valor diretamente, sem fazer média com vizinhos. É mais simples de implementar do zero com NumPy e suficiente para o que precisamos aqui.

&emsp;Depois, converto a imagem de BGR para escala de cinza pela fórmula

$$Y = 0.114 \cdot B + 0.587 \cdot G + 0.299 \cdot R$$

Os pesos são diferentes para cada canal porque o olho humano não é igualmente sensível a todas as cores, sendo mais sensível ao verde. Isso preserva melhor o contraste do que uma média simples dos três canais, e reduz a imagem de 3 canais para 1, simplificando tudo o que vem depois.

&emsp;Por último, aplico um filtro gaussiano com kernel $5 \times 5$ e $\sigma = 1.0$ para suavizar pequenas variações antes da segmentação. O kernel segue a função

$$G(x, y) = \exp\!\left(-\frac{x^2 + y^2}{2\sigma^2}\right)$$

normalizada para somar 1. A convolução é feita com `np.lib.stride_tricks.as_strided`, que cria janelas deslizantes sobre a imagem diretamente na memória sem copiar dados, evitando loops Python lentos e qualquer biblioteca externa de visão.

### Detecção de Bordas

&emsp;Para detectar o contorno do cachorro, optei por segmentação binária em vez de operadores de gradiente como o Sobel. Como o cachorro é escuro em um fundo claro, a separação por intensidade funciona muito melhor nesse caso. Tentei Sobel primeiro, mas ele capturava toda a textura do pelo e o desenho no turtlesim ficava ilegível.

&emsp;A binarização aplica um limiar $\tau = 140$:

$$B(x, y) = \begin{cases} 1 & \text{se } I(x, y) < \tau \\ 0 & \text{caso contrário} \end{cases}$$

&emsp;Após binarizar, aplico o algoritmo de maior componente conectado com BFS para descartar pequenos ruídos e manter apenas o blob principal do cachorro. Em seguida, executo um fechamento morfológico pequeno

$$\text{Close}(B) = \text{Erode}(\text{Dilate}(B))$$

com kernel de tamanho 3, que fecha frestas de 1 a 2 pixels sem distorcer a forma geral.

&emsp;Depois disso, o fill_holes faz um BFS a partir dos cantos da imagem pelos pixels de fundo. Qualquer pixel de valor 0 que não seja alcançável pelos cantos é um buraco interno e é preenchido com 1, tornando o cachorro uma forma sólida sem regiões vazias internas.

&emsp;Por fim, a borda é extraída por

$$\text{Border}(B) = B - \text{Erode}_4(B)$$

O que sobra são os pixels na fronteira entre o objeto e o fundo, formando uma borda de um pixel de espessura.

### Planejamento de Caminho

&emsp;Os pixels da borda são uma nuvem desordenada de coordenadas, então precisei ordená-los para a tartaruga percorrer o contorno de forma contínua. Usei o algoritmo do vizinho mais próximo: parte de um ponto qualquer e sempre vai para o ponto ainda não visitado com menor distância euclidiana

$$d(p, q) = \sqrt{(p_x - q_x)^2 + (p_y - q_y)^2}$$

Quando a distância entre dois pontos consecutivos passa de $0.2$ unidades do turtlesim, a caneta é levantada antes de mover, indicando um trecho desconectado do contorno.

&emsp;Para mapear os pontos para o espaço do turtlesim, calculei a escala com base no bounding box real dos pontos de borda

$$s = \frac{C - 2m}{\max(x_{max} - x_{min},\ y_{max} - y_{min})}$$

onde $C = 10.5$ é o tamanho do canvas e $m = 1.0$ é a margem. As coordenadas finais ficam

$$t_x = m + (x - x_{min}) \cdot s, \quad t_y = C - m - (y - y_{min}) \cdot s$$

O eixo Y é invertido porque na imagem cresce para baixo e no turtlesim cresce para cima. Usar o bounding box dos pontos em vez da imagem inteira garante que o cachorro ocupe o canvas independente do espaço vazio no fundo da foto.

### Controle ROS 2

&emsp;O nó `draw_node` usa dois serviços do turtlesim: o `/turtle1/set_pen` para levantar e abaixar a caneta, e o `/turtle1/teleport_absolute` para mover a tartaruga diretamente para uma coordenada $(x, y, \theta)$ sem passar pelo movimento físico simulado. Escolhi o teleport_absolute em vez do `/turtle1/cmd_vel` porque não precisaria calcular ângulos nem esperar o robô se deslocar, tornando o desenho mais preciso e simples de implementar. Cada serviço é chamado de forma síncrona com `call_async` e `spin_until_future_complete`.

## O que foi testado durante o desenvolvimento

&emsp;A primeira abordagem para detecção de bordas foi o operador Sobel, que calcula $|\nabla I| = \sqrt{G_x^2 + G_y^2}$ a partir de dois kernels de gradiente horizontal e vertical. O resultado foi um desenho completamente ilegível no turtlesim: como o Sobel detecta variações locais de intensidade, ele capturava toda a textura do pelo do cachorro, gerando centenas de bordas internas além do contorno externo. Tentei aumentar o limiar de threshold e o blur gaussiano (cheguei a testar sigma de 1.5 a 3.0 com kernels de 5x5 até 9x9), mas mesmo com filtros muito agressivos o resultado continuava cheio de linhas internas. A partir daí decidi mudar de abordagem.

&emsp;A troca para segmentação binária resolveu o problema de bordas internas, mas gerou outros. Com threshold de 100, a área do peito mais claro do bulldog ficava classificada como fundo, criando um buraco dentro do cachorro que o fill_holes não conseguia fechar porque essa região se conectava ao fundo pelos espaços entre as patas. Aumentar o threshold para 140 capturou o peito como parte do objeto e reduziu bastante esse problema.

&emsp;O fechamento morfológico também passou por ajuste. Comecei com size=13 para tentar fechar as lacunas entre as patas, mas isso foi longe demais: o kernel expandia tanto as regiões que as duas orelhas do cachorro se fundiam em uma única forma arredondada no topo. Reduzi para size=3, que fecha apenas frestas de 1 a 2 pixels sem distorcer a silhueta geral.

&emsp;No mapeamento para o turtlesim, a primeira versão usava a imagem inteira como referência para as coordenadas. Como o cachorro ocupa apenas parte da foto (com bastante fundo vazio acima e à direita), o desenho ficava espremido em um canto da tela. Trocar para o bounding box real dos pontos de borda resolveu isso: o cachorro passou a ocupar o canvas inteiro independente de quanto espaço vazio havia na foto original.

&emsp;Na parte do Docker, surgiram três problemas ao rodar pela primeira vez. O primeiro foi um conflito de versão do NumPy: o pip instalava a versão 2.x, mas o matplotlib do sistema do container tinha sido compilado contra a versão 1.x, causando erro de importação. A solução foi fixar `numpy<2` no Dockerfile. O segundo problema foi o display: a variável DISPLAY estava apontando para o socket Unix do XQuartz, que o Docker no Mac não consegue acessar diretamente. A solução foi usar `host.docker.internal:0` como endereço de display, que funciona via TCP. O terceiro problema foi de plataforma: a imagem base do ROS 2 estava sendo puxada como linux/amd64 em um Mac com chip Apple Silicon (arm64), causando emulação lenta e warnings. Adicionei `platform: linux/arm64` no docker-compose para forçar a arquitetura correta.

## Dificuldades Encontradas

&emsp;A maior dificuldade técnica foi implementar a convolução do filtro gaussiano sem bibliotecas de imagem. Usar `np.lib.stride_tricks.as_strided` exige entender como a memória de um array está organizada em strides: para uma imagem de shape $(H, W)$, os strides em bytes são $(W \cdot b,\ b)$. Reutilizar esses strides para criar janelas de shape $(H, W, K, K)$ permite acessar todos os patches simultaneamente sem copiar dados, mas entender e depurar esse comportamento levou bastante tempo.

&emsp;Outra dificuldade foi encontrar os parâmetros certos para a segmentação. Não existe um valor de threshold ou de kernel morfológico que funcione para qualquer imagem, e foi necessário testar várias combinações até chegar em um resultado visualmente correto. O processo foi iterativo: rodar, ver o resultado no turtlesim, identificar o que estava errado e ajustar um parâmetro de cada vez.

</div>
