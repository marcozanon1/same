# SAME — processamento de prontuários

O SAME lê PDFs, consulta o atendimento no hospital e permite gravar os dados validados no SQLite local ou organizar os arquivos por tipo, ano e mês. **Somente a ação Renomear e mover retira PDFs da origem.**

- [Uso diário no Windows](#uso-diário-no-windows)
- [Como interpretar os resultados](#como-interpretar-os-resultados)
- [Cancelar ou retomar um lote](#cancelar-ou-retomar-um-lote)
- [Primeira instalação no Windows](#primeira-instalação-no-windows)
- [Solução de problemas](#solução-de-problemas)
- [Comandos de terminal](#comandos-de-terminal)
- [Arquitetura](#arquitetura)

## Uso diário no Windows

Se esta for a primeira execução, siga a [instalação](#primeira-instalação-no-windows). Abra **SAME** pelo atalho da área de trabalho. Se usar o código-fonte, abra **Abrir-SAME.bat**. Mantenha os PDFs, os arquivos de triagem e as pastas de destino em locais com acesso restrito. Os nomes finais contêm dados pessoais.

### 1. Selecionar os documentos

Em **Pasta de origem dos PDFs**, clique em **Selecionar** e escolha a pasta que contém os documentos. O SAME lê apenas os PDFs diretamente nessa pasta. Cada PDF deve conter sua própria folha de identificação no final.

| Situação | O que fazer |
|---|---|
| Lote novo | Ajuste **Processos** se necessário. Comece com 2. Clique em **Iniciar triagem** e escolha onde salvar o novo arquivo `.jsonl`. |
| Lote já processado | Clique em **Abrir lote** e escolha o `.jsonl` original da triagem concluída. Para mover, selecione a mesma pasta de origem usada na triagem. |

O JSONL guarda uma linha por documento, com o resultado da leitura e um ID de processamento. Ao concluir uma nova triagem, a janela seleciona o arquivo automaticamente. **Guarde esse arquivo para retomar o lote.** Refazer a triagem cria novos IDs e pode duplicar registros no SQLite.

O SAME busca prontuário e registro na primeira página e o digitalizador na última. Marque **OCR completo** antes de iniciar se precisar dispensar os recortes de leitura. Mesmo nesse modo, o programa ignora as páginas intermediárias e inclui todas as páginas na contagem.

### 2. Consultar o hospital e decidir se deseja gravar

1. Clique em **Testar conexão hospitalar** para verificar a conexão e o preparo da consulta sem buscar pacientes.
2. Clique em **Validar** para consultar os candidatos no Firebird. Confira os totais em **Acompanhamento**. Essa operação preserva os PDFs e não grava no SQLite.
3. Se precisar registrar os dados localmente, clique em **Gravar localmente** e confirme. O programa consulta o hospital novamente e grava os documentos válidos.

A gravação no SQLite é opcional e independente da movimentação. Nenhuma etapa inicia a seguinte automaticamente.

### 3. Simular e mover os PDFs

Confira o campo **Pasta de destino • prontuarios**. No Windows, o valor inicial é `S:\DIGITALIZADOS COM OCR\prontuarios`. Se precisar alterar, indique a **raiz** do arquivo. Deixe a escolha do tipo, ano e mês para o SAME.

| Atendimento | Pasta final |
|---|---|
| Interno em dezembro de 2020 | `S:\DIGITALIZADOS COM OCR\prontuarios\interno\2020\12` |
| Externo em abril de 2025 | `S:\DIGITALIZADOS COM OCR\prontuarios\externo\2025\4` |

O tipo e a data de entrada vêm do hospital. Para cada ano processado, o SAME cria os meses de `1` a `12` em `interno` e `externo`. O nome segue este formato, com CPF de 11 dígitos e data completa.

```text
{nome_paciente}_{cpf}_{AAAA-MM-DD}_{registro}_{prontuario}_{convenio}.pdf
```

1. Clique em **Simular**. Confira **Aptos para mover** e os motivos de revisão. A simulação consulta o hospital e verifica os destinos sem criar pastas ou mover PDFs.
2. Confira se a unidade está acessível e se você tem permissão para criar pastas, gravar no destino e remover arquivos da origem. A simulação não testa a escrita na unidade.
3. Clique em **Renomear e mover** e confirme. O SAME repete a consulta, copia cada PDF válido, verifica o conteúdo no destino e só então remove a entrada original. Se o nome já estiver ocupado, preserva ambos os arquivos.

## Como interpretar os resultados

O painel **Acompanhamento** mostra a operação atual, a quantidade processada e os resultados agregados. Uma operação concluída pode ter itens para revisão.

| Resultado ou código | Significado e providência |
|---|---|
| Candidatos à consulta | O SAME encontrou as duas chaves. Use **Validar** para confirmar o atendimento. |
| Com digitalizador | Contagem complementar. Um candidato pode também estar nessa contagem. |
| `revisao_incompleto`, `revisao_ilegivel`, `revisao_conflito` | Confira a legibilidade e os rótulos da primeira página em ambiente autorizado. |
| Sem correspondência ou múltiplas correspondências | O hospital não retornou um único atendimento para o par de chaves. Encaminhe para revisão. |
| `dados_incompletos_ou_invalidos` | Confira os campos obrigatórios, incluindo o digitalizador e a quantidade de páginas. |
| IDs já gravados | O SQLite preservou o registro existente desse ID. |
| Já organizados | O PDF foi reconhecido no destino. Nenhuma nova movimentação foi necessária. |
| Conflitos de destino ou `arquivo_alterado` | Confira a origem e o destino antes de tentar novamente. Não sobrescreva arquivos. |
| Conferir origem e destino | A movimentação exige revisão. Pode haver uma cópia nas duas pastas. Confira ambas antes de remover qualquer arquivo. |

## Cancelar ou retomar um lote

Clique em **Cancelar operação** e aguarde o término da tarefa em andamento. Uma leitura por OCR ou consulta já iniciada pode levar algum tempo para terminar.

- **Triagem interrompida** — a interface mantém o sufixo `.parcial.jsonl` e bloqueia a abertura do arquivo. Inicie uma nova triagem com outro nome. Se usou o terminal, verifique se o comando terminou, pois um JSONL incompleto também pode ter a extensão comum.
- **Gravação ou movimentação interrompida** — os blocos confirmados e os PDFs já movidos permanecem no destino. Use **Abrir lote** com o JSONL concluído original. Para retomar a movimentação, confira as mesmas pastas e simule novamente antes de confirmar.

## Primeira instalação no Windows

### Instalar pelo executável

Execute `Instalar-SAME.exe` na conta Windows de quem vai operar o SAME. O instalador cria atalhos na área de trabalho e no menu Iniciar e inclui Python, PDFium, SQLite e Tesseract em português. Não é preciso instalar Docker ou manter um serviço de banco local.

Para configurar o hospital, abra `%LOCALAPPDATA%\SAME\.env` no Bloco de Notas, preencha os parâmetros do Firebird indicados abaixo e clique em **Testar conexão hospitalar**. O instalador preserva a configuração existente. O arquivo contém credenciais e deve ficar restrito ao usuário autorizado.

### Banco individual e cópia de segurança

O SAME cria `%LOCALAPPDATA%\SAME\banco\same.db` ao abrir a primeira operação de gravação. No Linux, usa `~/.local/share/SAME/banco/same.db`. Duas pessoas que usam a mesma conta do sistema compartilham o histórico. Use contas individuais. A deduplicação por ID vale dentro de cada banco.

**Histórico local** mostra o total de documentos gravados hoje, nos seis dias anteriores e antes desse período. A consulta funciona sem rede, assim como a triagem. Validar, gravar a partir da triagem comum, simular e mover exigem acesso ao Firebird.

O SQLite não cifra o arquivo por conta própria. Restrinja as permissões e use armazenamento criptografado conforme as regras do hospital. Para fazer backup, feche todas as instâncias e comandos do SAME, copie a pasta `banco` inteira para um local protegido e guarde os JSONLs concluídos separadamente. A desinstalação preserva o banco e o `.env`. Não use uma pasta compartilhada para o banco.

### Gerar o instalador (equipe técnica)

No GitHub, após integrar o fluxo à branch padrão, acesse **Actions → Instalador do SAME → Run workflow**. Baixe o artefato `Instalar-SAME` e extraia o executável. O fluxo é manual e inclui apenas o modelo de configuração vazio.

Para compilar localmente, use Windows x64 com Python 3.14 no PATH, Tcl/Tk, Tesseract com `por` e Inno Setup 6. Na raiz do projeto, execute no PowerShell

```powershell
.\windows\compilar.ps1
```

Se necessário, informe os caminhos com `-Interpretador`, `-Tesseract` (pasta), `-Modelo` (arquivo de idioma) e `-ISCC`. O script executa testes, gera `dist\SAME\SAME.exe` com PyInstaller, verifica a abertura da janela e gera `dist\Instalar-SAME.exe`. Distribua o instalador. O executável interno depende dos arquivos ao lado dele. Antes de distribuir, teste a instalação e a triagem de um PDF sintético em uma conta Windows limpa.

### Executar pelo código-fonte (alternativa)

Instale o Python 3.14 com Tcl/Tk e o iniciador `py`. Instale também o Tesseract com o idioma português e inclua a pasta do executável no `PATH`. Abra o PowerShell na pasta que contém `Abrir-SAME.bat` e execute os comandos abaixo. Se o ambiente `.venv` já estiver preparado, pule a criação.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m tkinter
tesseract --list-langs
```

Feche a janela de teste do Tkinter e confira se a lista do Tesseract inclui `por`. A triagem local já pode ser usada sem conexão com bancos de dados.

### Configurar os acessos pelo código-fonte

Crie o arquivo `.env` ao lado de `.env.example` somente se ele ainda não existir. Mantenha as credenciais fora do Git e restrinja o acesso ao arquivo.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

| Recurso | Configuração |
|---|---|
| Consulta, simulação e movimentação | Conecte-se à rede hospitalar. Preencha `FIREBIRD_HOST`, `FIREBIRD_DATABASE`, `FIREBIRD_USER` e `FIREBIRD_PASSWORD` com os dados da conta de leitura. Confirme a porta, o charset e o tempo limite com a equipe responsável. |
| Gravação local | O SQLite é integrado ao Python. Use uma conta com permissão para gravar no próprio perfil. |
| Destino na rede | Confirme que a unidade `S:` está mapeada para o usuário que abre o SAME e que a pasta `S:\DIGITALIZADOS COM OCR` existe. |

Abra **Abrir-SAME.bat**. Para iniciar pelo PowerShell e acompanhar eventuais erros de inicialização, use `.\.venv\Scripts\python.exe interface.py`.

## Solução de problemas

| Sintoma | Verificação |
|---|---|
| A janela não abre | Na versão instalada, repare a instalação. Pelo código-fonte, confirme que `.venv\Scripts\pythonw.exe` existe e repita o teste do Tkinter. Execute a interface pelo PowerShell. |
| **Validar** ou **Gravar localmente** desabilitado | Conclua a triagem ou abra um JSONL concluído. Aguarde qualquer operação em curso. |
| **Simular** ou **Renomear e mover** desabilitado | Além do lote, preencha as pastas de origem e destino. |
| O JSONL já existe | Para uma triagem nova, escolha outro nome. Para retomar, use **Abrir lote**. |
| Falha de OCR | Confira `tesseract --list-langs`, o idioma `por` e o acesso aos PDFs. Reabra o programa após alterar o `PATH`. |
| Falha na conexão hospitalar | Confira a rede, o bloco Firebird do `.env` e **Testar conexão hospitalar**. |
| Falha ao gravar | Confira o espaço livre, as permissões do perfil e se outro processo está gravando no banco. |
| Unidade de destino indisponível | Abra a pasta pelo Explorador de Arquivos com a mesma conta usada no SAME e confira as permissões. |

## Comandos de terminal

Execute os comandos a partir da raiz do projeto. Com o ambiente virtual ativo, use `python interface.py` para abrir a janela. Para usar os comandos abaixo no PowerShell sem ativar o ambiente, substitua `python` por `.\.venv\Scripts\python.exe`. Os comandos com `source`, `chmod` ou redirecionamento de entrada com `<` são para Bash.

### Triagem de prontuários em lote

Use Python 3.14, as dependências do projeto e Tesseract com o idioma português. O SAME extrai o prontuário e o registro da primeira página e o nome de quem digitalizou o documento da última. A triagem preserva os PDFs e funciona sem banco. A consulta hospitalar é uma etapa separada. A renomeação e a movimentação são opcionais e exigem um comando separado.

```bash
python processar.py .
python processar.py . -j 2 --saida triagem.jsonl
python processar.py . --completo --saida conferencia.jsonl
```

A leitura percorre apenas os PDFs diretamente na pasta indicada, sem seguir links simbólicos. A saída do terminal contém totais por estado e duração. A opção `--saida` cria um arquivo novo, privado (0600), com uma linha JSON por documento em ordem de conclusão. Cada linha inclui ID da tarefa, nome do arquivo, estado, prontuário, registro, digitalizador e quantidade total de páginas. Os dois números são strings para preservar zeros à esquerda e ficam nulos em caso de revisão ou erro. Restrinja o acesso a esse arquivo e apague-o quando não precisar mais dele.

O programa abre diretamente a primeira e a última página de cada PDF. Nunca procura informações nas páginas intermediárias. Uma folha de identificação avulsa gera seu próprio resultado. Para atribuir o responsável a um prontuário, a folha precisa estar no fim do mesmo PDF.

- **Primeira página** fornece as chaves de busca. O modo rápido aproveita o texto selecionável ou aplica Tesseract no cabeçalho à direita. Se faltarem rótulos, tenta a primeira página inteira.
- **Última página** fornece o campo `digitalizador` a partir do rótulo `DOCUMENTO DIGITALIZADO POR:`. O programa usa o texto selecionável ou aplica OCR na região da identificação e, se necessário, na página inteira. O nome fica separado dos campos de renomeação. Quando ausente ou ambíguo, o valor é `null`. O resumo mostra quantos arquivos têm esse campo em `com_digitalizador`.
- **Modo completo** com `--completo` dispensa os recortes no OCR. O limite de páginas permanece o mesmo. Em PDFs de uma página, o programa abre a página uma única vez.
- **Estados** incluem `candidato` (aguarda confirmação hospitalar), `revisao_incompleto`, `revisao_ilegivel`, `revisao_conflito`, `erro_pdf` e `erro_ocr`. O limite inicial de confiança do Tesseract para palavras com números é 80. Ajuste com amostras representativas antes de automatizar decisões. Erros de arquivos resultam em código de saída 1 ao final do lote.
- **Volume** ajuste `-j` conforme CPU e memória. O padrão usa até quatro processos, uma thread de OCR por processo e até duas tarefas pendentes por processo. Cada chamada ao Tesseract tem limite de 30 segundos. Compare tempos no mesmo lote antes de aumentar o paralelismo.

Execute `python -m unittest -v` para testar com documentos sintéticos. Os testes de OCR usam a fonte DejaVu Sans.

### Leitura integral de um PDF

Este comando imprime todo o texto e deve ser usado em ambiente privado. Para usar o ambiente já preparado, execute na raiz do projeto e substitua o caminho pelo do seu PDF.

```bash
python ler_pdf.py "documento.pdf" > texto.txt
```

O script usa o texto selecionável de cada página. Quando não encontra texto, renderiza a página a 300 dpi e aplica OCR em português. Em páginas com texto e imagens, o conteúdo das imagens pode ficar de fora.

### Consulta ao Firebird do hospital

Use uma conta hospitalar com permissão de leitura nas seis tabelas e execute em um ambiente com acesso à rede do hospital. Preencha as variáveis do bloco Firebird do `.env.example` no `.env`. Use `FIREBIRD_HOST` para o servidor e `FIREBIRD_DATABASE` para o alias ou caminho do banco visto pelo servidor. Defina `FIREBIRD_USER` e `FIREBIRD_PASSWORD` localmente. Ajuste porta (3050), charset da conexão (UTF8) e tempo limite em segundos (10) conforme o ambiente.

Com o ambiente virtual ativo e dependências instaladas, teste a conexão e o preparo da consulta sem buscar pacientes. Em seguida, valide o JSONL produzido por `processar.py`.

```bash
python hospital.py --testar
python hospital.py --triagem triagem.jsonl
```

Para repetir a validação e gravar os documentos válidos no SQLite local, use

```bash
python hospital.py --triagem triagem.jsonl --gravar
```

O Firebird é acessado em modo somente leitura. A consulta busca o par prontuário e registro nos atendimentos internos (`RICADINT`, tipo I) e externos (`RECADATE`, tipo E). Nos externos, exige correspondência de matrícula em `FCCTAEXT`, sem duplicar o atendimento quando existem várias remessas. Usa a data de `ATCABECATEND.DATA_HORA_ENTRADA` e o nome de `TBCONVEN` como convênio. Só aceita uma correspondência entre os dois tipos.

O programa reaproveita consultas do mesmo par em blocos de 500 documentos. O terminal exibe contagens sem dados pessoais. Itens pendentes ou inválidos, sem correspondência ou ambíguos ficam fora do envio e resultam em código de saída 1. Se a conexão falhar, o processamento para e os blocos já confirmados permanecem gravados. Reutilize a mesma triagem para evitar novos IDs.

### Renomear e organizar os PDFs

Use o JSONL de uma triagem concluída e indique em `--origem` a mesma pasta fornecida ao `processar.py`. Restrinja o acesso à pasta e ao JSONL, pois os nomes finais contêm dados pessoais. Evite alterações nos PDFs e nas pastas durante o processamento.

Primeiro simule. Depois de conferir as contagens, execute com `--aplicar` para mover os PDFs válidos. Ambas as operações consultam o Firebird em modo de leitura e são independentes da gravação no SQLite.

```bash
python renomear.py --triagem triagem.jsonl --origem . --destino "S:\DIGITALIZADOS COM OCR\prontuarios"
python renomear.py --triagem triagem.jsonl --origem . --destino "S:\DIGITALIZADOS COM OCR\prontuarios" --aplicar
```

Indique em `--destino` a raiz `prontuarios`. A pasta que a contém deve existir e a unidade deve estar acessível ao usuário que executa o programa. Sem essa opção, o destino é `prontuarios` dentro da origem.

A simulação não cria pastas. Ao mover, o programa cria as pastas `interno` e `externo` e, para cada ano encontrado, os meses de `1` a `12` em ambos os tipos. O tipo vem de `CA.TP_ATENDIMENTO`. O ano e o mês vêm de `CA.DATA_HORA_ENTRADA`.

| Atendimento | Destino relativo |
|---|---|
| Interno em dezembro de 2020 | `interno\2020\12` |
| Externo em abril de 2025 | `externo\2025\4` |

- Novas triagens incluem `sha256` para candidatos. O programa confere o conteúdo antes de mover e reconhece um PDF já organizado ao repetir o lote. Triagens antigas sem esse campo dependem do nome original para localizar o PDF e não permitem essa conferência.
- O programa copia para um temporário na pasta de destino, confere o conteúdo, publica sem sobrescrever e verifica o PDF final antes de remover o original. Isso permite mover entre unidades diferentes. No Windows a publicação usa renomeação exclusiva. Em sistemas POSIX o destino precisa aceitar links físicos. Em caso de `revisao_movimento`, confira as duas entradas antes de intervir.
- Colisões, arquivos alterados e dados inválidos resultam em revisão e código de saída 1. Os demais itens podem prosseguir. Uma interrupção mantém os movimentos já concluídos. Para retomar, use o mesmo JSONL.

## Configuração técnica e administração

### Recriar o ambiente no Ubuntu

Use Python 3.14 com os módulos venv e Tkinter correspondentes. Confirme a versão de `python3` antes de criar o ambiente. Para abrir a interface, use uma sessão gráfica.

```bash
sudo apt-get update
sudo apt-get install -y python3-venv python3-tk tesseract-ocr tesseract-ocr-por fonts-dejavu-core
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
tesseract --list-langs
```

### Envio de documentos ao SQLite individual

O módulo `enviar_banco.py` grava os seis campos da renomeação, o digitalizador e a quantidade total de páginas do PDF, incluindo a folha de identificação. Cada linha da tabela `prontuarios` representa um documento. O ID da triagem e a data de criação são campos de controle. A tabela não guarda o PDF nem o texto do OCR.

O comando `hospital.py --triagem triagem.jsonl --gravar` acrescenta em memória ao resultado de cada candidato o objeto `internacao` com a única internação retornada pelo hospital. Preserve o ID e os dois identificadores da triagem. Um exemplo fictício de linha de entrada é

```json
{"id":"00000000000000000000000000000001","estado":"candidato","prontuario":"001234","registro":"000056","digitalizador":"Equipe Sintética","quantidade_paginas":120,"internacao":{"nome_paciente":"Paciente Fictício","cpf":"012.345.678-90","data_internacao":"2025-04-02","registro":"000056","prontuario":"001234","convenio":"Convênio Teste"}}
```

O comando `enviar_banco.py` exige um JSONL já enriquecido com `internacao`. A consulta hospitalar mantém esse objeto em memória e preserva o JSONL original. Para gravar a partir da triagem comum, use **Gravar localmente** ou `hospital.py --triagem triagem.jsonl --gravar`. Para um arquivo já enriquecido, execute

```bash
python enviar_banco.py enriquecido.jsonl
```

Também é possível chamar `enviar(conexao, documentos)` diretamente com um iterável de dicionários e uma conexão dedicada criada por `conectar()`. Feche a conexão com `contextlib.closing` após o uso. Processa até 500 entradas por transação e confirma cada lote separadamente.

- Registros incompletos, chaves divergentes, CPF inválido ou data inválida entram na contagem `revisao`. O programa retorna código 1 quando há itens para revisão ou falha de execução. Um arquivo de triagem sem os dados hospitalares não gera gravações.
- Reenviar o mesmo ID mantém a linha original e incrementa `ids_existentes`. Em caso de falha, reenvie o mesmo arquivo. Uma nova execução da triagem gera IDs novos, mesmo para PDFs já processados.
- A suíte `python -m unittest -v` usa bancos SQLite temporários e dados sintéticos.

### Migração opcional do MySQL antigo

O SAME inicia com um banco individual vazio. Se já houver dados, preserve o volume e o `.env` antigos. **Migre somente se o usuário de destino estiver autorizado a receber todos os registros da tabela**. Um banco compartilhado não identifica quais linhas pertencem a cada operador.

Com a origem em execução, na conta de destino e no ambiente Python do projeto, mantenha as variáveis antigas `MYSQL_PASSWORD`, `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER` e `MYSQL_DATABASE` no `.env` do projeto. Execute

```bash
python -m pip install mysql-connector-python==26.10.0
python migrar_mysql.py --confirmar
```

O utilitário lê apenas `prontuarios` em transação de leitura, valida os dados e copia os IDs e horários de criação para SQLite em blocos de até 500 linhas. Verifique as contagens de gravação, IDs existentes e revisão. Repetir a migração preserva os IDs já importados. O Compose e os scripts em `docker/mysql/` permanecem para acesso ao legado.

## Arquitetura

| Módulo | Responsabilidade |
|---|---|
| `same/dominio.py` e `same/identificacao.py` | Modelos, validações e identificação de campos em texto |
| `same/triagem.py` e `same/atendimentos.py` | Processamento paralelo, validação hospitalar e envio por lotes |
| `same/renomeacao.py` | Nome final e movimentação por tipo, ano e mês |
| `same/infra/` | PDFium, Tesseract, JSONL, configuração, Firebird e SQLite |
| `same/servicos.py` | Operações públicas para o terminal e a interface |
| `same/interface.py` | Janela local em Tkinter |
| `same/tarefas.py` | Execução em segundo plano, progresso e cancelamento |
| `tests/` | Testes de regressão, integração e concorrência |

### Integração com a tela

O exemplo mostra as funções que um botão e um temporizador podem chamar. Crie a tarefa no evento do botão, mantenha a referência na tela e consulte o progresso em intervalos regulares. Ao iniciar uma aplicação desktop, proteja o ponto de entrada com `if __name__ == "__main__":` para que os processos de OCR não recriem a janela.

```python
from pathlib import Path
from same.servicos import triar_para_interface, validar_triagem
from same.tarefas import Tarefa

def iniciar_triagem(pasta: Path, destino: Path) -> Tarefa:
    return Tarefa(triar_para_interface, pasta, processos=2, completo=False, saida=destino)

def iniciar_validacao(triagem: Path) -> Tarefa:
    return Tarefa(validar_triagem, triagem)  # Somente consulta
```

- Use `tarefa.progresso()` para obter `estado`, `processados`, `totais` e `erro`. A triagem atualiza as contagens por PDF e os serviços de banco por bloco. Não há contagem prévia da pasta. Exiba a quantidade processada e os motivos de revisão.
- Enquanto o estado for `executando` ou `cancelando`, mantenha o temporizador ativo. Nos estados `concluida`, `cancelada` ou `falha`, encerre a atualização. Uma tarefa concluída pode conter itens para revisão. Evite `aguardar()` na thread da tela.
- O botão de cancelamento chama `tarefa.cancelar()`. O cancelamento é cooperativo. OCR e consultas já iniciados podem demorar a terminar. Um JSONL parcial permanece no disco e transações já confirmadas permanecem no SQLite. Não envie automaticamente uma triagem interrompida.
- Para testar a conexão, use `Tarefa(testar_hospital)` com a função de `same.servicos`. Para uma ação explícita de gravação, use `Tarefa(validar_triagem, triagem, gravar=True)`. Cada operação abre e fecha suas próprias conexões. Não compartilhe conexões entre telas ou tarefas.
