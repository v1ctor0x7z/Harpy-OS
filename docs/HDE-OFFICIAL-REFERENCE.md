# HARPY HDE — referência visual oficial

A interface oficial do HARPY HDE deve reproduzir a composição aprovada pelo proprietário do projeto: barra superior, trilho vertical esquerdo, lançador em duas colunas, painel de sistema no alto à direita, gerenciador de arquivos à direita embaixo e dock central inferior.

## Arte de referência

O arquivo original fornecido pelo proprietário deve ser preservado sem redesenho e instalado como:

`/usr/share/harpy/hde/harpy-desktop-reference.webp`

No repositório, o caminho esperado é:

`hde/assets/harpy-desktop-reference.webp`

A imagem de referência enviada nesta conversa não foi incorporada automaticamente ao Git porque o conector de repositório disponível aceita arquivos de texto pela API de conteúdo, mas não transfere diretamente o binário anexado. Até que o binário original seja adicionado nesse caminho, o HDE usa o SVG de fallback existente. Não substitua a arte original por uma nova imagem gerada.

## Interação

O QML mapeia as áreas visuais da referência para os lançadores permitidos do HDE. Os comandos continuam sujeitos à lista de aplicativos permitidos em `SystemInfo`. Métricas reais e widgets nativos independentes devem substituir gradualmente as áreas estáticas da arte composta, mantendo as mesmas posições, dimensões, cores e estilo.

## Regra de identidade

O mascote é a harpia brasileira (*Harpia harpyja*). Não usar águia-careca nem trocar o papel de parede/identidade visual por temas de outras distribuições.
