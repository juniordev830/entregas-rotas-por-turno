# Selecionar um único turno válido

Uma opção de turno repetida não deve trocar silenciosamente a seleção do
relatório. A chave normalizada de um turno também não pode ficar vazia.

## Critérios de aceitação

- Repetir `--turno`, mesmo com o mesmo valor, retorna erro de uso e não
  escreve relatório em nenhum formato.
- Um rótulo que fica vazio ao retirar acentos e espaços não é um turno
  válido, nem no cadastro de demonstração nem na opção da CLI.
- Filtros válidos, ordenação, contagens, formatos e regras de divisão
  dos trechos continuam iguais. Nenhuma saída chama serviços externos.
