# Orientações para agentes do projeto SAME

Estas instruções valem para todo o repositório.

## Objetivo e escopo

O SAME prepara PDFs de atendimentos internos e externos para renomeação. O fluxo atual faz a triagem, consulta o Firebird hospitalar e permite gravar os dados validados no MySQL local. **A renomeação ainda não foi implementada.** Preserve os PDFs originais em todas as etapas atuais.

Mantenha a triagem, a consulta, a persistência e a futura renomeação em módulos separados. Ao trabalhar na API, consulte `.agents/skills/fastapi/SKILL.md`.

## Arquitetura e interfaces

- Preserve os comandos `processar.py`, `hospital.py` e `enviar_banco.py` como entradas de terminal. Mantenha argumentos, mensagens e códigos de saída fora do núcleo.
- Centralize os modelos em `same/dominio.py` e as regras de reconhecimento em `same/identificacao.py`. Mantenha SQL, drivers, OCR e JSONL em `same/infra/`. A coordenação dos lotes fica em `same/triagem.py` e `same/atendimentos.py`.
- A futura interface deve chamar as funções de `same/servicos.py` por meio de `same.tarefas.Tarefa`. Não execute scripts por subprocesso para interpretar a saída do terminal. Atualize a tela pela thread principal usando `progresso()` e solicite interrupção com `cancelar()`. Não bloqueie a tela com `aguardar()`.
- Transmita apenas contagens e códigos de erro pelo progresso. Abra as conexões na própria tarefa. Mantenha a validação sem gravação como padrão. Não encadeie gravação após falha ou cancelamento. Um JSONL parcial não representa a conclusão do lote.
- Mantenha os testes em `tests/`. Verifique a compatibilidade dos comandos, o cancelamento antes da gravação, a proteção de informações pessoais e a execução real do OCR em segundo plano.

## Triagem em lote com `processar.py`

- Leia **prontuário e registro na primeira página** e **DOCUMENTO DIGITALIZADO POR: na última**. Ignore todas as páginas intermediárias, inclusive com `--completo`. Conte todas as páginas do PDF, incluindo a folha de identificação. Em um PDF de página única, abra a página uma só vez.
- Nunca associe uma folha avulsa a outro PDF pelo nome ou pela ordem dos arquivos. Se o responsável não puder ser identificado, mantenha `digitalizador` nulo. Não use o campo de usuário do sistema como substituto.
- Aproveite o texto selecionável. Em digitalizações ou páginas mistas, use Tesseract em português nos recortes dos modelos conhecidos. Amplie a leitura para a página relevante quando necessário. O modo `--completo` dispensa os recortes. O limite inicial de confiança para números é 80.
- Associe cada chave ao respectivo rótulo e preserve zeros à esquerda. Não deduza dígitos ilegíveis. Separe casos incompletos, ilegíveis ou conflitantes para revisão. O estado `candidato` indica apenas que há um par para consulta.
- Para grandes volumes, mantenha a fila limitada, o PDFium isolado por processo e uma thread do Tesseract por processo. Ajuste `-j` conforme CPU e memória. Evite carregar o lote inteiro em memória.
- A opção `--saida` cria um JSONL privado com uma linha por documento em ordem de conclusão. Preserve os campos `id`, `arquivo`, `estado`, `prontuario`, `registro`, `digitalizador` e `quantidade_paginas`. O utilitário separado `ler_pdf.py` imprime o texto integral e não deve ser usado na triagem em lote.

## Consulta hospitalar com `hospital.py`

Use `firebirdsql` com conta de leitura, `readonly=True` e limites de tempo para conexão e consulta. O Compose fornece apenas o MySQL local. O acesso ao Firebird depende da rede hospitalar e das variáveis `FIREBIRD_HOST`, `FIREBIRD_DATABASE` (alias ou caminho no servidor), `FIREBIRD_USER` e `FIREBIRD_PASSWORD`. Os padrões de `FIREBIRD_PORT`, `FIREBIRD_CHARSET` e `FIREBIRD_TIMEOUT` são 3050, UTF8 e 10 segundos. Confirme esses valores no ambiente de destino.

As referências de esquema são `1 - Prontuários Internos.txt` e `2 - Prontuários Externos.txt`. Mantenha os filtros adicionais de segurança da consulta implementada.

| Atendimento | Origem | Filtros e vínculos |
|---|---|---|
| Interno | `RICADINT RI` | `CA.TP_ATENDIMENTO = 'I'`, `RI.PRONT` e `RI.REG` |
| Externo | `RECADATE RE` | `CA.TP_ATENDIMENTO = 'E'`, `RE.PRONT` e `RE.REG`. Use `EXISTS` em `FCCTAEXT` por matrícula para evitar duplicação por remessa. |

- Consulte **as duas chaves juntas** com parâmetros nos dois ramos do `UNION ALL`. Nunca tente novamente com apenas uma chave. Reutilize resultados por par dentro de cada bloco de até 500 documentos.
- Exija uma única correspondência entre os dois tipos. Rejeite ausência, ambiguidade ou divergência das chaves retornadas. Compare valores inteiros numericamente e preserve a grafia original das chaves da triagem. Para colunas textuais, mantenha os zeros na comparação.
- Obtenha prontuário, nome e CPF de `RICADPAC`, registro de `RI.REG` ou `RE.REG`, data de entrada de `ATCABECATEND.DATA_HORA_ENTRADA` e nome do convênio de `TBCONVEN.NOME`. Use somente a parte da data. Não substitua campos ausentes por texto do OCR, data de emissão ou data de cirurgia.

## Gravação local com `enviar_banco.py`

- O módulo `hospital.py` acrescenta o objeto `internacao` em memória. Reutilize os modelos `Internacao` e `Documento` para validar CPF, data, chaves, campos obrigatórios, digitalizador e quantidade positiva de páginas. A execução direta de `enviar_banco.py` exige JSONL já enriquecido.
- Grave uma linha por documento em `same.prontuarios` conforme `docker/mysql/02-prontuarios.sql`. Armazene os seis campos do nome, o digitalizador, a quantidade de páginas, o ID de processamento e a data de criação. A tabela `extracoes_prontuario` de `docker/mysql/01-schema.sql` é separada e destinada a extrações por página.
- Use transações de até 500 entradas. O reenvio do mesmo `id_processamento` preserva a linha existente. Documentos distintos podem compartilhar o mesmo par de chaves. **Para retomar um envio, reutilize o JSONL original.** Refazer a triagem gera novos IDs e pode duplicar documentos.
- Encaminhe falhas individuais para revisão e prossiga com os demais itens. Se a conexão falhar, interrompa o envio e preserve os blocos já confirmados. Informe contagens e motivos por código sem expor dados pessoais.

## Regras para implementar a renomeação

Gere e valide o destino antes de alterar o arquivo. Disponibilize simulação em ambiente autorizado. Renomeie somente após todas as validações e preserve os bytes do PDF. Se o nome já estiver correto, encerre sem alteração. Em caso de colisão, preserve ambos os arquivos, inclusive sob concorrência. Mantenha o digitalizador e a quantidade de páginas fora do nome.

### Convenção proposta para o nome

Até que o hospital defina outra convenção, use a ordem abaixo.

```text
{nome_paciente}_{cpf}_{data_internacao}_{registro}_{prontuario}_{convenio}.pdf
```

- Formate o CPF com 11 dígitos sem pontuação e a data como `AAAA-MM-DD`.
- Preserve os acentos e normalize espaços. Remova caracteres de controle e substitua separadores de caminho e caracteres incompatíveis com o sistema de arquivos.
- Gere apenas um nome de arquivo no diretório autorizado. Recuse campos vazios após a limpeza, caminhos que escapem desse diretório e nomes acima do limite do sistema. Não corte identificadores para fazer o nome caber.

## Privacidade e acesso

- O próprio nome final contém dados pessoais. Restrinja a visualização dos arquivos e prévias a pessoas autorizadas. Não inclua nomes de arquivo, caminhos, CPF, identificadores hospitalares, parâmetros SQL ou texto extraído em logs, mensagens de erro ou telemetria.
- Use dados sintéticos em testes, exemplos e documentação. Mantenha PDFs reais, extrações, backups e segredos fora do Git. Não envie prontuários a serviços externos.
- Separe a configuração hospitalar da configuração local. Guarde segredos em variáveis de ambiente ou no `.env` ignorado pelo Git. Use apenas valores fictícios em `.env.example`.
- Persista no MySQL local somente o necessário para o fluxo. Evite salvar o texto integral do prontuário por padrão.

## Desenvolvimento e verificação

Execute os comandos na raiz. Consulte `README.md` para preparar o ambiente e o `.env`.

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
tesseract --list-langs
docker compose config -q
python -m ruff check .
python -m unittest -v
```

Confirme que o Tesseract lista `por`. Para testar o MySQL local com dados fictícios em tabela temporária, execute `docker compose up -d --wait` e `TESTAR_MYSQL=1 python -m unittest -v`. O SQL de inicialização só roda na criação do volume. Para alterar um banco existente, forneça uma migração que preserve os dados. Não apague o volume para aplicar mudanças.

### Comandos de operação

| Comando | Efeito |
|---|---|
| `python processar.py . -j 2 --saida triagem.jsonl` | Cria uma nova triagem local dos PDFs da pasta. |
| `python hospital.py --testar` | Testa conexão e preparo do SQL sem consultar pacientes. |
| `python hospital.py --triagem triagem.jsonl` | Consulta o hospital e valida os dados sem gravar no MySQL. |
| `python hospital.py --triagem triagem.jsonl --gravar` | Consulta o hospital e grava os documentos válidos no MySQL. |

Diferencie testes com dados sintéticos de uma validação no servidor real. O modo sem gravação ainda acessa o hospital quando recebe uma triagem.

### Cobertura de testes

Mantenha testes automatizados com PDFs sintéticos, diretórios temporários e consulta hospitalar simulada. Cubra pelo menos os seguintes casos.

- PDF textual, digitalizado e misto, zeros à esquerda e identificadores conflitantes.
- Acesso somente à primeira e à última página, contagem total e identificação do digitalizador em texto e imagem.
- Reenvio do mesmo ID, documentos distintos da mesma internação e reversão da transação em caso de falha.
- Mesmo prontuário com registros distintos, consulta sem resultado, múltiplos resultados, tempo limite e campos inválidos.
- Nome final com os seis campos na ordem prevista, caracteres especiais, colisão, simulação e reprocessamento.
- Conteúdo do PDF preservado após sucesso, original intacto em falhas e ausência de dados pessoais nos logs.

Antes de concluir uma mudança, execute as verificações aplicáveis e informe quais passaram e quais ficaram pendentes. Atualize o README quando mudar comandos, configuração ou comportamento.
