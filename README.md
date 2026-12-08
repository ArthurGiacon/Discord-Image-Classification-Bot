# Discord Image Classification Bot

Bot de Discord que analisa imagens e sugere a categoria visual mais compatível. O foco inicial é reconhecer animais — incluindo **golfinho e girafa** —, mas o catálogo também inclui objetos do dia a dia, alimentos e paisagens.

## O que ele faz

- Recebe imagens anexadas a mensagens do Discord.
- Compara a imagem com uma lista editável de categorias em português e inglês.
- Mostra a identificação mais compatível e até duas alternativas.
- Sinaliza resultados ambíguos em vez de afirmar uma resposta como certeza.
- Devolve uma imagem com um resumo da classificação.
- Permite adicionar novas categorias editando `models/classes.json`.
- Limita o tamanho das imagens e a frequência de uso por pessoa.

## Inteligência artificial

O projeto usa OpenCLIP com o modelo multilíngue `hf-hub:laion/CLIP-ViT-B-32-xlm-roberta-base-laion5B-s13B-b90k`, pré-treinado `laion5b_s13b_b90k`. Esse modelo compara os recursos visuais de uma imagem com descrições de texto. O projeto utiliza classificação *zero-shot*: não precisa receber previamente exemplos rotulados de cada animal ou objeto para começar a comparar categorias. A documentação do OpenCLIP lista essa arquitetura e esse checkpoint multilíngue; veja as referências no fim deste README.

**Importante:** a pontuação retornada pelo modelo é similaridade entre imagem e descrição, não uma probabilidade calibrada de acerto. O modelo também não foi treinado especificamente com um conjunto de imagens criado para esta tarefa. O resultado é uma sugestão e pode errar, principalmente quando a imagem está desfocada, mostra vários assuntos ou contém uma categoria ausente do catálogo.

## Categorias incluídas

- **Animais:** golfinho, girafa, cachorro, gato, leão, elefante, zebra, cavalo, tigre, urso, macaco, panda, pinguim, papagaio, águia, coruja, tartaruga, tubarão, baleia, borboleta, cobra, coelho, raposa, lobo, sapo, veado, galinha, pato e outro animal.
- **Objetos:** celular, computador, televisão, livro, mochila, relógio, cadeira, sofá, bola, garrafa e óculos.
- **Alimentos:** pizza, hambúrguer, maçã e banana.
- **Natureza e paisagens:** árvore, flor, praia e montanha.

As classes estão em `models/classes.json` e podem ser alteradas sem modificar o código principal.

## Como funciona

1. O usuário envia uma imagem e pode escrever uma pergunta.
2. O bot valida o tipo, o tamanho e a integridade do arquivo.
3. O modelo OpenCLIP transforma a imagem em uma representação numérica.
4. O texto de cada categoria do catálogo também é transformado em uma representação numérica.
5. O sistema calcula a similaridade entre a imagem e cada categoria, ordena os resultados e seleciona as melhores correspondências.
6. O bot responde em português e envia uma imagem-resumo.

## Estrutura do projeto

```text
Discord-Image-Classification-Bot/
├── bot.py
├── inference.py
├── responses.py
├── requirements.txt
├── .env.example
├── .gitignore
├── instalar_windows.bat
├── iniciar_windows.bat
├── INICIO_RAPIDO.md
├── LICENSE
├── models/
│   ├── classes.json
│   └── README.md
├── screenshots/
│   └── README.md
└── tests/
    ├── test_catalog.py
    └── test_responses.py
```

## Requisitos

- Windows 10/11 para usar os scripts `.bat`.
- Python 3.11 de 64 bits.
- Internet na primeira execução para instalar as dependências e baixar os pesos do modelo.
- Conta Discord e um servidor onde você possa adicionar um bot.
- 8 GB de RAM são recomendados. A execução em CPU é possível; uma GPU compatível pode acelerar a análise.

O modelo multilíngue pode exigir alguns GB livres durante a instalação e o primeiro carregamento. O peso baixado fica no cache local, não dentro do repositório.

## Instalação no Windows

1. Instale Python 3.11 em https://www.python.org/downloads/ e marque **Add Python to PATH**.
2. Extraia o ZIP em uma pasta, por exemplo `C:\Discord-Image-Classification-Bot`.
3. Execute `instalar_windows.bat`.
4. Crie o bot do Discord (instruções abaixo).
5. Abra `.env`, cole o token em `DISCORD_TOKEN=` e salve.
6. Execute `iniciar_windows.bat`. Na primeira execução, aguarde o download do modelo.

Se `.env` ainda não existir, o instalador cria uma cópia de `.env.example`.

## Criar o bot no Discord

1. Entre em https://discord.com/developers/applications.
2. Clique em **New Application**, dê o nome `Image Classifier` e crie.
3. Abra **Bot** e gere um token. Guarde-o em segredo e não o envie no chat.
4. Em **Bot → Privileged Gateway Intents**, habilite **Message Content Intent**.
5. Abra **OAuth2 → URL Generator**, selecione o escopo `bot` e as permissões `View Channels`, `Send Messages`, `Read Message History` e `Attach Files`.
6. Abra o endereço gerado, escolha seu servidor e autorize.
7. Cole o token no arquivo `.env` local.

## Testar no Discord

Use os comandos:

```text
!ajuda
!categorias
!status
```

Depois envie uma imagem com perguntas como:

```text
Que animal é esse?
Isso é um golfinho ou uma baleia?
O que aparece nesta foto?
```

O bot classifica a imagem inteira e mostra as principais categorias correspondentes. Ele não desenha caixas de localização em volta de cada objeto.

## Configurações

Edite o arquivo `.env`:

```env
DISCORD_TOKEN=COLE_SEU_TOKEN_AQUI
CLIP_MODEL_NAME=hf-hub:laion/CLIP-ViT-B-32-xlm-roberta-base-laion5B-s13B-b90k
CLIP_PRETRAINED=
CLASS_CATALOG_PATH=models/classes.json
MINIMUM_SIMILARITY=0.18
MINIMUM_SIMILARITY_MARGIN=0.012
BOT_PREFIX=!
MAX_IMAGE_BYTES=8388608
MAX_IMAGES_PER_MESSAGE=1
RATE_LIMIT_SECONDS=4
LOG_LEVEL=INFO
```

Os limiares são filtros iniciais para evitar respostas excessivamente confiantes. Eles não transformam a pontuação de similaridade em probabilidade e podem precisar de ajuste após testes com imagens reais.

## Adicionar mais animais ou objetos

Abra `models/classes.json` e adicione uma categoria no formato:

```json
{
  "name": "capivara",
  "group": "animais",
  "prompt_pt": "uma capivara, roedor grande que vive perto da água",
  "prompt_en": "a capybara, a large rodent that lives near water"
}
```

Salve o arquivo e reinicie o bot. Não é preciso treinar pesos novamente para adicionar uma categoria ao catálogo zero-shot.

## Testes automatizados

```powershell
python -m pip install pytest
python -m pytest -q
```

Os testes verificam o carregamento do catálogo e as respostas. A análise real de imagens exige instalar os pacotes de IA, baixar os pesos e configurar um token Discord válido.

## Capturas de tela

A pasta `screenshots/` contém instruções para guardar evidências reais depois de executar o bot. Não foram criadas capturas simuladas nem resultados inventados.

## Publicação no GitHub

Crie um repositório público vazio chamado `Discord-Image-Classification-Bot` e envie os arquivos desta pasta. Os comandos estão em `INICIO_RAPIDO.md`. Antes de publicar, verifique que `.env` não está incluído. O arquivo `.gitignore` já bloqueia tokens, ambientes virtuais e caches.

## Referências técnicas

- [OpenCLIP — repositório e instruções de uso](https://github.com/mlfoundations/open_clip)
- [OpenCLIP — modelos pré-treinados, incluindo o modelo multilíngue XLM-Roberta](https://github.com/mlfoundations/open_clip/blob/main/docs/PRETRAINED.md)
- [Cartão do modelo multilíngue LAION CLIP ViT-B/32 XLM-Roberta](https://huggingface.co/laion/CLIP-ViT-B-32-xlm-roberta-base-laion5B-s13B-b90k)
- [Discord Developer Portal](https://discord.com/developers/applications)

## Licença

MIT. Consulte [`LICENSE`](LICENSE).
