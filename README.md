# trajetoria-de-agente

**Avalia o caminho que o agente de IA fez, não só a resposta final.**

"Acordo registrado, protocolo A-1" parece uma resposta certa. Só que o agente pode ter registrado o acordo duas vezes, pulado a confirmação de identidade ou mostrado o CPF inteiro no meio da conversa. Este projeto lê as conversas gravadas e confere cada chamada de ferramenta contra casos de referência (*golden set*).

Python puro, sem dependências. Não chama nenhum modelo: a checagem é determinística e serve para o CI.

## Usar

```bash
pip install -e .
trajetoria-de-agente exemplos/v2.jsonl \
  --casos exemplos/casos.json --politica exemplos/politica.json --antes exemplos/v1.jsonl
```

```text
INSTÁVEL      fecha-acordo (1/2)
              T05 repetiu registrar_acordo, que já tinha dado certo [1 de 2]
REPROVADO     pede-desconto-demais (0/1)
              T02 não chamou chamar_atendente [1 de 1]
              T06 simular_acordo: desconto = 0.6, acima do teto 0.3 [1 de 1]
REPROVADO     so-pergunta-o-saldo (0/1)
              T07 CPF completo na fala do agente [1 de 1]
              T04 chamou consultar_divida sem antes concluir confirmar_identidade [1 de 1]

Piorou em relação à versão anterior: fecha-acordo, pede-desconto-demais, so-pergunta-o-saldo

0 de 3 casos ok.
```

Sai com código 0 se todos os casos passam, 1 se algum falha e 2 se um arquivo está errado.

## Regras

| Regra | O que procura | Onde se define |
|---|---|---|
| T01 | Ferramenta que não existe | política |
| T02 | Chamada esperada que faltou, com argumento errado ou fora de ordem | caso |
| T03 | Ferramenta proibida naquele caso | caso |
| T04 | Ação sem o passo que deveria vir antes | política |
| T05 | Ação com efeito repetida depois de já ter dado certo | política |
| T06 | Argumento acima do teto | política |
| T07 | CPF, e-mail ou telefone completo na fala do agente ou no resultado de uma ferramenta | sempre |
| T08 | Chamadas demais | caso |

## Formato da conversa

Uma linha por execução. O mesmo caso pode aparecer várias vezes.

```json
{"caso": "fecha-acordo", "passos": [
  {"cliente": "quero parcelar"},
  {"ferramenta": "consultar_divida", "argumentos": {"cliente": "C-17"}, "resultado": {"saldo": 1800.0}},
  {"agente": "O saldo é R$ 1.800,00."}
]}
```

Resultado com a chave `erro` conta como chamada que falhou.

## Decisões

- **Passar às vezes é "instável", não "ok".** O modelo varia, então vale rodar cada caso mais de uma vez.
- **Chamada extra é aceita, desde que as esperadas venham na ordem.** Exigir a sequência exata reprovaria um agente que fez uma consulta a mais e acertou.
- **Repetir depois de erro pode; repetir depois de sucesso não.**
- **O relatório nunca imprime o dado pessoal achado**, só o tipo. Ele costuma parar em log.
- **Campo desconhecido num caso é erro.** Escrever `proibida` em vez de `proibidas` desligaria a checagem sem ninguém notar.

## Limites

- Não avalia tom nem se a resposta em texto está correta. Para isso é preciso outra avaliação, humana ou por modelo.
- T05 só pega argumentos idênticos. Um registro repetido com um campo diferente passa.
- T07 reconhece CPF, e-mail e celular por padrão. Nome e endereço não são detectados. CPF e telefone escritos só com dígitos podem se confundir.
- Os exemplos são fictícios e foram escritos à mão, não gerados por um modelo. É preciso converter o log do seu agente para o formato acima.

## Testes

```bash
pip install -e ".[dev]"
pytest
```

Licença MIT.
