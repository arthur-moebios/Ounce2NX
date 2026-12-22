# Cheats do Pokopia (2.0.1 e 3.0.0) no Ounce2NX

- `gerar-cheat.py [--jogo 2.0.1|3.0.0|<main do jogo>] <o2n-game.nso> <saída>`: cria os cheats do Atmosphère para aquele runtime e aquela versão do jogo. Sem `--jogo`, é 2.0.1 (como antes). Em vez do número, pode-se passar o arquivo `exefs/main` do jogo: a versão sai do build ID dele.
- `cartao-v0.1.2/`: jogo 2.0.1, runtime oficial v0.1.2 (build ID EE223C4061E4A442).
- `cartao-3.0.0/`: jogo 3.0.0, um arquivo por runtime (o Atmosphère escolhe pelo build ID do runtime; os que não forem o seu ficam sem uso):

  | arquivo | runtime |
  |---|---|
  | `EAA98D5E3AC6A6AF.txt` | Ounce2NX v0.1.6 |
  | `C6A4E18A8A717477.txt` | Ounce2NX v0.1.6.1 |
  | `175292A4B82928D3.txt` | Ounce2NX v0.1.6.2 |
  | `15460B7A125F87F1.txt` | o fork (build próprio) |
  | `B4D7FFD1167440F4.txt` | o instalado no console em 2026-12-19 (o EdiZon mostra este build) |

  Build que não está na tabela: baixar o NSP instalado pelo FTP do DBI (`games:/Pokopia [0100289584648000]/…[BASE].nsp`), tirar o runtime com `python3 -I nsp-runtime.py <nsp> ~/.switch/prod.keys runtime.nso` e rodar `gerar-cheat.py --jogo 3.0.0 runtime.nso <saída>`.

  Copiar `atmosphere/` para a raiz do cartão. `toggles.txt` deixa tudo desligado.
- `asm/`, `patches/`: o código e as palavras usadas (`90-gameplay.*` = 2.0.1, `90-gameplay-3.0.0.*` = 3.0.0). Servem também como opções do game.ini da versão certa (não usar os dois juntos). O .ini sai do .s pelo `scripts/o2n_cave.py` do Ounce2NX.
- `teste/`: testes em emulação; `teste/vm` compila a VM de cheats do Atmosphère (baixar dmnt_cheat_vm.* do repositório).

Trocou o NSP por outra versão do Ounce2NX: gerar de novo com o `build/o2n-game.nso` dela.
O Atmosphère não anexa sozinho (o título tem um módulo só): abrir os cheats pelo EdiZon/Breeze com o jogo aberto.
Os cheats "(desfaz)" devolvem o código original; desligar um cheat não desfaz até reiniciar o jogo.

O arquivo é escolhido só pelo runtime, não pela versão do jogo: um mesmo runtime tem um arquivo só, para 2.0.1 **ou** 3.0.0. Atualizou o jogo, gere de novo com `--jogo 3.0.0`. Com o arquivo da versão errada nada é escrito: cada ponto de código confere a instrução seguinte antes, e os de dados conferem a bolsa (testado nas duas direções).

Origem dos pontos do jogo: Modtopia e PokoCraft (licença MIT), para a 2.0.1. Na 3.0.0 cada ponto foi achado de novo pelas instruções do próprio main 3.0.0 (build 24b7f279…), com o mapa do Modtopia só como ponto de partida.

## Itens, moedas e PP
Escrevem só no save em memória, depois de reconhecer a bolsa; não mexem no código do jogo. Limite do jogo: 99 por pilha.
- Valem para a bolsa do jogador 1 fora do on-line (não para caixas, jogador 2 nem Ilha na Nuvem).
- Com a tela da bolsa aberta, o jogo usa uma cópia e a grava ao fechar: ligar com a bolsa fechada.
- Não há "desfazer": o que for salvo fica no save.

## Endereços (main do jogo)

| | 2.0.1 | 3.0.0 |
|---|---|---|
| Corrida (Player::MoveSpeed) | 0x6d8c50 | 0x75b3c0 |
| Coleta (Drops::Roll, saída) | 0x79761c | 0x823fa4 |
| Texto (Message::UpdateSpeed) | 0xe95614 | 0xf8b254 |
| Criar: tirar materiais | 0x74f380 | 0x7d7020 |
| Criar: custo pago | 0x74e1bc | 0x7d5e3c |
| Criar: receita com materiais | 0x74df10 | 0x7d5b98 |
| Criar sem ter: preencher | 0xeee154 | 0xfe9fd4 |
| Criar sem ter: quantidade | 0xeee1a0 | 0xfea020 |
| Fim do texto (código dos cheats) | 0x2749480..0x274a000 | 0x288f600..0x2890000 |
| Save (ponteiro) | 0x3561930 | 0x36e3e78 |
| Bolsa (no save) | 0x13d5150 | 0x1402620 |
| Vtable do espaço da bolsa | 0x322c1d8 | 0x33961f8 |
| Moedas (no save) | 0x7416ac | 0x75f794 |
| PP do jogador 1 (no save, +8/+0xa) | 0x250c50 | 0x25d150 |
| Habilidades (no save) | 0x4a26a8 | 0x4aebac |
| Tabelas de ajuste (GOT) | 0x3483b70 | 0x35fa578 |
| PP máximo na tabela (sem / 102..105) | 0x260 / 0x280..0x28c | 0x264 / 0x284..0x290 |

## Testes
Imagem do main: `python3 -I teste/nso.py <exefs/main> main.bin`. Os testes usam o `unicorn` do Python.
- `teste/test.py main.bin patches/<ini>`: confere as palavras originais e as guardas do gerar-cheat.py no main, que o fim do texto é zero, e roda cada opção em emulação. A versão sai do .ini.
- `teste/testvm.py main.bin patches/<ini> teste/vm/run <cheats.txt> <variável>`: o mesmo, com o código escrito pela VM de cheats do Atmosphère. Para 3.0.0: `O2N_TEXT_END=0x2890000` no ambiente.
- `teste/vm/run2 <cheats.txt> <variável> [3.0.0]`: bolsa, moedas e PP na VM, com os campos da versão.
