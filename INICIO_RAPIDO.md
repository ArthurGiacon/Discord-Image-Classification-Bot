# Comece por aqui — Windows

Este bot classifica imagens de animais, objetos, alimentos e paisagens. Entre os animais do catálogo estão **golfinho e girafa**. O modelo multilíngue usa OpenCLIP em modo zero-shot, então não é necessário criar um dataset para começar. O catálogo é editável em `models/classes.json`.

## 1. Instalar

1. Instale Python 3.11 de 64 bits e marque “Add Python to PATH”.
2. Execute `instalar_windows.bat`.
3. Aguarde a instalação do PyTorch/OpenCLIP. Na primeira execução, os pesos do modelo também serão baixados; reserve alguns GB livres e tenha internet disponível.

## 2. Criar o bot Discord

1. Acesse https://discord.com/developers/applications e entre na sua conta.
2. Clique em **New Application** e dê o nome `Image Classifier`.
3. No menu **Bot**, gere um token e guarde-o em segredo.
4. Habilite **Message Content Intent**.
5. Em **OAuth2 → URL Generator**, marque o escopo `bot` e as permissões `View Channels`, `Send Messages`, `Read Message History` e `Attach Files`.
6. Abra o link gerado, selecione o servidor e autorize.
7. Abra `.env` nesta pasta e cole o token depois de `DISCORD_TOKEN=`.

## 3. Iniciar

Execute `iniciar_windows.bat`. Quando o terminal indicar que o bot conectou, use `!ajuda` e `!status` no servidor. Em seguida, envie uma foto e pergunte, por exemplo: “Que animal é esse?”.

## 4. Personalizar categorias

Edite `models/classes.json`, adicionando `name`, `group`, `prompt_pt` e `prompt_en`. Reinicie o bot após salvar.

## 5. Publicar no GitHub
O repositório público `ArthurGiacon/Discord-Image-Classification-Bot` já foi criado. Execute `publicar_github_windows.bat` para enviar o projeto. O Git pode abrir uma janela de autenticação no navegador. O script não envia `.env` nem credenciais.
