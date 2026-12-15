# Manual do usuário | SoloSync

**IFRN — Campus São Paulo do Potengi · Informática para Internet · 2026**  
Carlos Eduardo Costa de Lemos e Luiz Felipe da Silva.

## 1. Apresentação

O SoloSync ajuda produtores rurais a organizar suas propriedades, delimitar áreas de cultivo, acompanhar plantios e registrar atividades de manejo, irrigação, ocorrências e colheitas. O sistema é acessado pelo navegador.

## 2. Quem pode usar

- **Produtor rural (usuário cadastrado):** gerencia suas propriedades e os registros associados à sua conta.
- **Administrador:** responsável pela administração técnica do sistema e suporte. Não é necessário ter acesso administrativo para usar as funções agrícolas.

## 3. Primeiro acesso

### Acesso de demonstração

Para testar o SoloSync, utilize a [instalação de demonstração](http://68.211.161.194/).

- **Usuário:** `eduardo`
- **Senha:** `Terca3Terceiro#`

Conta compartilhada exclusivamente para testes. Utilize apenas dados fictícios e não reutilize esta senha em contas pessoais. A disponibilidade depende do servidor.

1. Abra o endereço do sistema fornecido pela equipe. Em uma instalação local, o endereço é http://127.0.0.1:8000/.
2. Clique em **Cadastrar** ou **Cadastre-se aqui**.
3. Informe um nome de usuário, crie uma senha que atenda aos requisitos exibidos e confirme-a.
4. Clique em **Cadastrar**. O sistema deverá abrir o cadastro da primeira propriedade.
5. Nos próximos acessos, clique em **Entrar**, preencha **Usuário** e **Senha** e confirme.

Se esquecer a senha, solicite ajuda à equipe responsável. A tela de login consultada não apresenta um botão de recuperação de senha; não compartilhe sua senha com terceiros.

## 4. Conhecendo a tela principal

O **Dashboard** é a tela que reúne os indicadores de propriedades, talhões, plantios ativos e áreas em preparo. A tabela **Plantios em Andamento** mostra o progresso dos cultivos.

O menu lateral permite acessar **Minhas Propriedades**, **Meus Talhões**, **Meus Plantios**, **Nova Propriedade**, **Novo Talhão**, **Novo Manejo** e **Nova Irrigação**. As ações rápidas do Dashboard também permitem registrar ocorrências.

## 5. Tarefas do produtor

### 5.1 Como cadastrar uma propriedade

1. No menu, clique em **Nova Propriedade**.
2. Preencha o nome, a cidade e a UF. Exemplo fictício: Fazenda Modelo, São Paulo do Potengi, RN.
3. No mapa, encontre o local. Se desejar, utilize o botão de localização, permitindo o acesso à localização quando solicitado.
4. Selecione a ferramenta de polígono no mapa e marque os vértices do terreno. Clique no primeiro ponto novamente para fechar o contorno.
5. Confira os limites e a área total em hectares.
6. Clique no botão de salvar a propriedade.
7. Abra **Minhas Propriedades** para conferir o registro.

**Resultado esperado:** a propriedade aparece na lista e no mapa. Se a localização não estiver disponível, navegue pelo mapa manualmente.

### 5.2 Como consultar uma propriedade

1. Clique em **Minhas Propriedades**.
2. Pesquise pelo nome ou pela cidade.
3. Confira as informações do cartão e a localização no mapa.
4. Clique em **Ver Talhões** para acessar as áreas daquela propriedade.

### 5.3 Como cadastrar um talhão

1. Clique em **Novo Talhão**.
2. Selecione a propriedade correspondente.
3. Informe nome, tipo de solo, sistema de irrigação e observações, quando necessário.
4. No canto superior esquerdo do mapa, selecione **Polígono**.
5. Marque os limites da área dentro da propriedade e feche o desenho.
6. Confira a área calculada em m² e salve.

**Resultado esperado:** o talhão aparece em **Meus Talhões**. Se houver sobreposição ou se o desenho ultrapassar os limites da propriedade, ajuste o contorno.

### 5.4 Como cadastrar e acompanhar um plantio

1. Abra **Meus Plantios** e clique em **Novo Plantio**.
2. Escolha o talhão.
3. Selecione o status e informe a cultura, variedade quando aplicável, data de plantio e ciclo em dias.
4. Se o cultivo for perene e não tiver ciclo definido, marque **Ciclo indeterminado**. No status de preparo do talhão, o sistema aplica regras próprias e não exige data/ciclo de cultivo.
5. Clique em **Salvar**.
6. Na lista de plantios, consulte o registro e abra **Detalhes** para acompanhar as atividades.

**Resultado esperado:** o plantio é vinculado ao talhão. Quando houver data e ciclo definidos, o sistema calcula o progresso e a previsão de colheita.

### 5.5 Como registrar um manejo

1. Clique em **Novo Manejo** ou **Registrar Manejo** no Dashboard.
2. Selecione o plantio e informe a data.
3. Escolha a operação, como adubação, poda ou capina.
4. Informe o produto/insumo, a dosagem ou quantidade e, se necessário, observações.
5. Clique em **Salvar**.

**Resultado esperado:** a atividade é registrada no plantio correspondente.

### 5.6 Como registrar uma irrigação

1. Clique em **Nova Irrigação**.
2. Selecione o plantio/talhão.
3. Informe a data e a hora da irrigação.
4. Registre a duração em horas e o volume em milímetros, quando conhecidos.
5. Acrescente observações, se necessário, e salve.

**Resultado esperado:** a irrigação aparece no histórico do plantio.

### 5.7 Como registrar uma ocorrência

1. Abra o Dashboard e clique em **Registrar Ocorrência**.
2. Escolha o plantio e informe a data.
3. Selecione o tipo de ocorrência, como praga, doença ou dano climático.
4. Descreva o problema e a ação tomada, quando aplicável.
5. Clique em **Salvar**.

### 5.8 Como registrar uma colheita

1. Acesse **Meus Plantios**.
2. No plantio ativo ou em colheita, clique em **Colher**.
3. Informe a data, a quantidade colhida (opcional) e as observações.
4. Escolha se deseja finalizar o plantio ou mantê-lo em colheita contínua.
5. Clique em **Confirmar Colheita**.

### 5.9 Como editar, excluir e sair

Abra a lista de propriedades, talhões ou plantios e utilize o ícone de lápis para editar. Altere as informações e salve. Para remover um registro, utilize o ícone de lixeira e confirme somente depois de verificar os dados: a exclusão pode remover registros associados. Para encerrar sua sessão, clique em **Sair**.

## 6. Mensagens do sistema

| Mensagem ou situação | O que fazer |
|---|---|
| Conta criada com sucesso | Cadastre sua primeira propriedade. |
| Propriedade cadastrada com sucesso | Consulte o registro em Minhas Propriedades. |
| Ciclo estimado é obrigatório se não for indeterminado | Informe um ciclo positivo ou marque ciclo indeterminado quando apropriado. |
| O talhão deve ser desenhado dentro dos limites da propriedade | Redesenhe o contorno dentro da área. |
| Sobreposição de talhão | Ajuste o desenho para não ocupar a área de outro talhão. |
| Localização indisponível | Navegue pelo mapa manualmente. |
| Login ou cadastro não concluído | Confira os campos e solicite suporte caso o erro persista. |

## 7. Perguntas frequentes

**Preciso instalar um aplicativo?** Não. Use um navegador com conexão à internet para acessar a instalação disponibilizada pela equipe.

**Posso cadastrar mais de uma propriedade?** Sim, repita a tarefa de cadastro para cada área.

**Qual é a diferença entre propriedade e talhão?** A propriedade é a fazenda, sítio ou chácara; o talhão é uma área de cultivo dentro dela.

**O mapa não aparece. O que faço?** Verifique a conexão, recarregue a página e tente novamente. Se persistir, informe à equipe.

**Posso acessar pelo celular?** Utilize o navegador do celular. A disposição das telas pode variar conforme a largura da tela.

**O manual é o endereço do sistema?** Não. O GitHub Pages hospeda a documentação. A aplicação SoloSync precisa estar disponível em um servidor próprio.

## 8. Contato e suporte

Equipe: Carlos Eduardo Costa de Lemos e Luiz Felipe da Silva. Para solicitar suporte, utilize o [repositório do SoloSync](https://github.com/eduardolemoscosta/SoloSync) ou [registre uma issue](https://github.com/eduardolemoscosta/SoloSync/issues/new). Informe a tarefa, a mensagem de erro, o dispositivo e, se possível, uma captura sem dados pessoais.

[Manual técnico](manual-tecnico.md) · [Registro de usabilidade](teste-usabilidade.md)

**Nota:** instruções conferidas com os arquivos do repositório. As capturas da versão de apresentação estão disponíveis no manual HTML ilustrado preparado separadamente; a publicação desse arquivo ainda precisa ser feita.
