# Entregas por turno com Google Maps

**Navegação** · [Rodar](#rodar) · [Uso](#uso) · [Google Maps](#google-maps) · [Código e estudo](docs/ENGENHARIA_REVERSA.md)

Agrupe destinos por turno e gere links com até quatro entregas em cada trecho.

## Rodar

Na raiz do repositório, use Python 3.10 ou mais recente. Não é preciso
instalar pacotes nem configurar chave. Comece pelo resumo, que não
exibe endereços ou links:

```bash
python app.py exemplo.json --resumo
python app.py exemplo.json --turno manhã --resumo
python -m unittest discover -v
```

O arquivo de demonstração produz as seguintes contagens:

| Seleção | Turnos | Entregas | Trechos | Retornos à base |
| --- | ---: | ---: | ---: | ---: |
| Todos os turnos | 2 | 6 | 3 | 0 |
| Apenas manhã | 1 | 5 | 2 | 0 |

Para inspecionar o itinerário detalhado, execute `python app.py exemplo.json`.
O programa só imprime os links, não abre o Google Maps. Para usar os seus
dados, copie `exemplo.json` para outro arquivo, ajuste `base` e a lista
`entregas` (cada item tem `turno` e `local`) e passe o caminho da cópia.
A entrada não é modificada.

## Uso

Os turnos recebem lotes respeitando a ordem de cadastro. A chegada de um lote vira a origem do seguinte dentro do mesmo turno. O roteiro usa a sequência fornecida e pode ser reordenado no arquivo antes da execução.

<!-- mapa-arquitetura: referencia-2026-12-17 -->
## Arquitetura e fluxo de dados

```mermaid
flowchart TD
    subgraph MAPA["Fluxo do projeto"]
        subgraph entry["ENTRADA"]
            input("Cenário JSON<br/>arquivo ou stdin")
            parse("Leitura limitada e seleção de opções<br/>app.py · ler_entrada / main")
            input -->|"fornece cenário"| parse
        end
        subgraph planning["PLANEJAMENTO LOCAL"]
            plan("Validação, turnos e trechos<br/>app.py · run")
            links("Links com paradas e retorno<br/>app.py · rota")
            plan -->|"monta os links"| links
        end
        subgraph outputs["SAÍDAS NO TERMINAL"]
            report("Itinerário ou contagens")
            json("Relatório JSON<br/>app.py")
            csv("Relatório CSV<br/>relatorio_csv.py")
            report -->|"serializa"| json
            report -->|"formata"| csv
        end
        parse -->|"passa entregas e opções"| plan
        plan -->|"devolve o roteiro"| report
    end
    classDef blue fill:#f0f4ff,stroke:#5975a2,color:#17243b
    classDef green fill:#effbf4,stroke:#537b66,color:#17243b
    classDef peach fill:#fff6eb,stroke:#95664c,color:#17243b
    class input,parse blue
    class plan,links green
    class report,json,csv peach
    style entry fill:#dce7fa,stroke:#5975a2,color:#17243b,rx:12px,ry:12px
    style planning fill:#dceee5,stroke:#537b66,color:#17243b,rx:12px,ry:12px
    style outputs fill:#f5e6d9,stroke:#95664c,color:#17243b,rx:12px,ry:12px
    style MAPA fill:#e4e8fb,stroke:#9b8cba,color:#232642
```

A CLI em [app.py](app.py) lê o cenário, valida as entregas, aplica a seleção
de turno e monta os trechos. Ela gera os links localmente e não consulta
o Google Maps nem altera a entrada. A saída detalhada contém o itinerário;
nos modos de resumo, saem só as contagens. O módulo
[relatorio_csv.py](relatorio_csv.py) escreve as duas versões em CSV.

## Google Maps

Os links seguem a documentação de [Maps URLs](https://developers.google.com/maps/documentation/urls/get-started) e abrem o app ou site sem chave. Confira no Maps a rota oferecida, a cobertura de transporte e as condições do momento. Os valores numéricos no arquivo de exemplo são demonstrações.

## Estado do projeto

Versão 1.0.0 funcional por linha de comando, sem interface web. Usa apenas a biblioteca padrão do Python. Os testes executam os exemplos e verificam as regras do projeto.

## Validar sem emitir relatório

Use `python app.py exemplo.json --validar` para verificar o arquivo e a geração
do roteiro sem imprimir itinerário, contagens ou links. Também aceita `-` para
ler da entrada padrão. Em caso de erro, o comando sai com código 2; entradas
válidas não geram saída. A opção não se combina com as três exportações.

## Exportação para planilha

Use `python app.py exemplo.json --csv > relatorio.csv` para exportar o itinerário das entregas por turno. O CSV usa ponto e vírgula, conserva a ordem do relatório e inclui o cabeçalho mesmo quando a seleção está vazia. O JSON continua sendo a saída padrão.

Também é possível encadear a ferramenta com outro comando usando `-` como entrada. Exemplo em um terminal Bash:

```bash
cat exemplo.json | python app.py -
```

Para manter os relatórios gerenciáveis, o arquivo de entrada aceita até 500 entregas por execução. Os turnos são agrupados ignorando maiúsculas/minúsculas, acentos e grafias tipográficas equivalentes (por exemplo, `Manhã` e `𝐌𝐀𝐍𝐇𝐀`). Cada trecho comporta até quatro entregas ligadas em sequência.

Se um endereço contém `|`, ele encerra o trecho em vez de virar parada
intermediária, pois o Google Maps usa esse caractere para separar paradas.
O trecho seguinte começa no mesmo endereço e a ordem das entregas é preservada.

Arquivos e entrada padrão JSON são limitados a 1 MB (1.000.000 bytes). Este limite vale mesmo quando as entregas seriam divididas em vários links de rota.

Nomes de turnos, endereços e a base devem usar caracteres Unicode completos.
O programa rejeita escapes JSON com metade de um caractere antes de gerar
qualquer relatório. Acentos e emojis válidos continuam aceitos.

## Selecionar um turno

Use `python app.py exemplo.json --turno manhã` para gerar só o roteiro da manhã. A busca ignora maiúsculas/minúsculas, acentos e espaços nas pontas. Um nome inexistente gera erro, sem relatório. O filtro também funciona com `--csv` e `--resumo`: nesse último formato, os totais consideram apenas o turno selecionado e não revelam seu nome. Sem o filtro, o relatório continua abrangendo todos os turnos. Informe `--turno` uma única vez. Rótulos que ficam vazios após remover acentos e espaços são inválidos. Veja os [critérios de seleção](docs/specs/turno-inequivoco.md).

## Limitar entregas por trecho

Use `python app.py exemplo.json --entregas-por-trecho 2` para montar
trechos de até duas entregas, sem mudar a ordem cadastrada. Aceita de
1 a 4; sem a opção, o limite continua sendo 4. O limite de tamanho dos
links pode reduzir ainda mais um trecho. Combine com `--turno`, `--csv` ou
`--resumo`; o retorno ao depósito continua separado.

## Retorno ao depósito

Informe `"retornar_base": true` no JSON para adicionar um trecho de retorno ao depósito ao final de cada turno, caso a última entrega não seja na base. O trecho contém `retorno_base: true`, `destino`, uma lista vazia de entregas e um link de navegação. No CSV, o retorno tem ordem zero e o local é a base. O total de trechos inclui o retorno. Por padrão, a opção é desativada. Não estima distância, duração nem trânsito em tempo real.

Use `python app.py exemplo.json --com-retorno --resumo` para estimar uma
volta à base por turno sem editar o cenário (o exemplo mostra dois retornos).
Não há trecho extra se a última entrega já for na base. As opções
`--com-retorno` e `--sem-retorno` são mutuamente exclusivas.

Use `--sem-retorno` para gerar um relatório de ida mesmo se o arquivo pedir
retorno à base. A opção não altera o JSON de entrada e vale para o itinerário
em JSON, o CSV e os resumos.

## Código e roteiro de estudo

Como dividir um turno em trechos garantindo que nenhum endereço seja perdido? O [guia de engenharia reversa](docs/ENGENHARIA_REVERSA.md) reúne o mapa dos módulos e uma pergunta técnica baseada no projeto.

Mantido por [João Junior](https://github.com/juniordev830).

## Privacidade das rotas

Para compartilhar só contagens, use `python app.py exemplo.json --resumo`. A saída JSON informa os totais de turnos, entregas, trechos e retornos, sem mostrar os nomes dos turnos, os endereços nem os links. Os retornos também estão incluídos em `total_trechos`. A opção não se combina com `--csv`, que exporta o itinerário detalhado.

Para abrir os mesmos totais em uma planilha, use `python app.py exemplo.json --resumo-csv`. O CSV tem um cabeçalho e uma linha de contagens, respeita os filtros e não inclui nomes de turnos, endereços ou links.

Consulte [tratamento de localização](docs/PRIVACIDADE_LOCALIZACAO.md) antes de usar endereços reais ou publicar relatórios.


## Distribuição fonte 1.0.0 (Linux)

A versão local usa a biblioteca padrão do Python 3.10+ (CI 3.10, 3.12 e
3.13), sem incluir o interpretador. A [licença MIT](LICENSE) existente
acompanha o código e a documentação autorais; o exemplo usa bairros
públicos em um cenário demonstrativo, não um roteiro real de entregas.
Não são incluídos mapas, dados de trânsito ou serviços de terceiros.

Em um checkout limpo, execute:

```sh
python app.py --version
python tools/pacote.py entregas-rotas-por-turno-1.0.0.zip
python tools/verificar.py
```

O verificador compara dois ZIPs por conteúdo e SHA-256, extrai em pasta
temporária, testa a CLI real, analisa URLs sem abri-las, verifica o SHA-256
da entrada, repete os testes e mede a mediana de cinco processos com
10, 100 e 500 entregas fictícias. Não há promessa de latência de produção.
Não se incluem dados locais nem o histórico Git. Para reverter, extraia
a versão anterior validada em outro diretório; não há migração de dados.

A CLI gera links em ordem cadastrada, não otimiza nem calcula percursos,
distâncias ou prazos. A utilização dos links no serviço de mapas e a
adequação ao trânsito, cobertura e regras de uso daquele serviço precisam
ser verificadas pelo operador; o teste local não consulta esse serviço.
Veja [CHANGELOG](CHANGELOG.md) e [privacidade](docs/PRIVACIDADE_LOCALIZACAO.md).

Use entrada regular UTF-8 (BOM aceito) ou stdin. Links simbólicos finais,
FIFOs, dispositivos e controles C0/C1/DEL, salvo tabulação e quebras de
linha, são rejeitados. O Linux confirma a identidade do arquivo aberto;
use diretórios confiáveis e não edite a entrada simultaneamente. Em erro
de leitura ou chaves JSON repetidas, o diagnóstico não revela caminhos
ou chaves. Erros retornam código 2 sem relatório parcial. O shell pode
truncar o original antes de iniciar a CLI se a saída for redirecionada
para o mesmo caminho; use arquivo de destino novo.
