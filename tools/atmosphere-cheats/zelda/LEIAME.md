# Cheats do Zelda: Ocarina of Time no Ounce2NX

Ferramentas de depuração do Hookshot (porte de PC do jogo) refeitas como cheats do Atmosphère, para andar rápido
pelo mapa testando gráficos: viajar para os lugares principais e trocar de idade (só de ligar o cheat), mudar a hora,
voar, correr mais, vida e rupias, itens para passar por tudo, e todo o equipamento só de ligar (sem base nem atalho).

Jogo: atualização 131072 (main e0f3ccfa…), NSP do Ounce2NX com program id `01003B3F305EA000`.

- `gerar-cheat.py <o2n-game.nso> <saída>`: cria `<saída>/atmosphere/contents/01003B3F305EA000/cheats/<build ID>.txt`
  e `toggles.txt` (tudo desligado). `--info` mostra o tamanho de cada cheat.
- `cartao/`: já gerado para vários runtimes (os arquivos convivem; o Atmosphère escolhe pelo build ID). O do runtime
  atual do console é `048181D6752611F3.txt` (EVT221, `~/o2n-v015-out/rel-evt221/o2n-game.nso`). Em 2026-12-20 (viagem
  só de ligar) todos foram refeitos com o payload novo, menos `853134BD96B77D3D.txt` (fork main ec2bb54, EVT208: o
  `o2n-game.nso` dele não existe mais; ficou com o payload e os nomes antigos, com atalho para viajar).

  Copiar o `.txt` do runtime para `atmosphere/contents/01003B3F305EA000/cheats/` do cartão. O `toggles.txt` daqui é
  tudo desligado: só copiar se quiser zerar o do console (o console tem `dmnt_always_save_cheat_toggles`, o dmnt grava
  ali o que estava ligado ao fechar o jogo; um nome que não existe mais é ignorado, e o que não está lá começa
  desligado, porque o console tem `dmnt_cheats_enabled_by_default = 0`).
- Runtime novo: `python3 -I gerar-cheat.py ~/o2n-mode-profiles/build/o2n-game.nso cartao` (o `o2n-game.nso` com que
  o NSP foi empacotado). Só o arquivo do build ID novo muda; o `toggles.txt` sai igual.
- `payload/`: o código que vai para dentro do jogo (C e assembly, `build.sh` refaz `payload.bin` e `payload.json`;
  precisa do `aarch64-linux-gnu-gcc`). Não muda com o runtime.
- `teste/`: testes (ver abaixo).

O Atmosphère não anexa sozinho: abrir os cheats pelo EdiZon/Breeze com o jogo aberto, como no Pokopia.

## Como usar
**O limite de 1024 opcodes:** o Atmosphère soma os opcodes de todos os cheats ligados; passando de 1024 ele não roda
**nenhum** (nem os que cabiam): nada funciona, sem aviso. As três partes da base somam 760, o Todo o equipamento 486:
os dois juntos já passam. Foi o que aconteceu no console em 2026-12-20 (base + Mercado + vida + rupias + itens + todo o
equipamento ligados = 1634): nenhum cheat rodou, e por isso nenhum atalho funcionou.

1. Com o jogo já no mapa (save carregado) e o resto desligado, ligar **Instalar base 1/3, 2/3 e 3/3** juntas. Em um
   segundo o código está no jogo. **Depois desligar as três** (o código fica até fechar o jogo; os nomes lembram
   disso); ao reabrir o jogo, ligar de novo.
2. Ligar o que quiser usar. Sem a base ligada cabe quase tudo junto (ex.: um destino + trocar idade + hora + vida +
   rupias + itens + todo o equipamento = até 997). Com a base ligada só cabem uns 260: um destino + hora + vida, ou uma
   velocidade (`--info` do gerador mostra o tamanho de cada um).
3. Desligar um cheat desliga a função em ~1 s (voo, velocidade, vida e rupias param sozinhos).

**Todo o equipamento** é à parte: não usa a base nem atalho. Ligar **Todo o equipamento 1/2 e 2/2 juntas** (as duas
são uma coisa só; não coube em um cheat). Pode ser antes de carregar o save: quando o Link aparece no mapa com o save
carregado, ele recebe uma vez o que não tem da lista abaixo, e depois nada mais (o que você gastar não volta enquanto
ficar ligado). Para dar de novo (outro save, ou repor o gasto): desligar as duas, andar uns 10 s com o Link no mapa,
ligar de novo. As duas somam 486 opcodes: cabem junto com um destino + trocar idade + hora + vida (até 699), mas **não**
junto com as três partes da base (760): instale a base e desligue-a antes, ou depois.

**Viajar** e **Trocar idade** não têm atalho: agem uma vez ao ligar o cheat (no jogo; ligar no EdiZon/Breeze e
voltar ao jogo). O **voo** vale enquanto o cheat está ligado. Os dois atalhos que ficaram usam **ZL+ZR segurados** e
mais um botão (vale o aperto, segurar não repete):

| cheat | atalho | o que faz |
|---|---|---|
| Instalar base 1/3, 2/3, 3/3 (…, depois desligar) | — | põe o código no fim do .text do jogo e liga um desvio na atualização do Link |
| Viajar: *lugar* (32 cheats) | — (ligar) | vai para o lugar, na idade atual, uma vez ao ligar (deixe **um** destino ligado) |
| Trocar idade (com um destino ligado) | — (ligar) | troca criança/adulto e carrega o destino ligado na outra idade, uma vez ao ligar |
| Hora do dia +3h | ZL+ZR+Direita | cada aperto põe a próxima hora de 06, 09, 12, 15, 18, 21, 00, 03 |
| Voo livre (enquanto ligado) | — (ligar) | analógico esquerdo move (relativo à câmera), R sobe, L desce |
| Velocidade 1.5x / 2x / 3x (andando) | — | multiplica a velocidade do Link com o analógico (ligar uma só) |
| Vida infinita | — | mantém a vida no máximo |
| Rupias 200 / 500 / 1000 | — | mantém pelo menos esse tanto (ligar a da sua carteira: inicial 200, média 500, grande 1000) |
| Itens para explorar | ZL+ZR+R3 | dá o que falta de: Longshot, Botas de Pairar e de Ferro, Túnicas Zora e Goron, Escama de Ouro, Manoplas de Ouro, Martelo, Ocarina do Tempo, Lente da Verdade, Bolsa de Bombas grande e 20 bombas |
| Todo o equipamento 1/2 e 2/2 (so ligar) | — (ligar as duas) | dá uma vez o que falta de: Espadas Kokiri, Mestra e de Biggoron; Escudos Deku, Hyliano e Espelho; Túnicas Goron e Zora; Botas de Ferro e de Pairar; Estilingue, Bolsa de Sementes maior e 30 Sementes Deku; Arco, Aljava maior e 30 Flechas; Flechas de Fogo, Gelo e Luz; Bumerangue; Gancho e Longshot; Martelo; Lente da Verdade; Fogo de Din, Vento de Farore, Amor de Nayru; Magia, Magia Dupla e Defesa Dupla; Bolsa de Bombas maior e 20 Bombas; 20 Bombchus; 10 Galhos e 20 Nozes Deku; 4 Garrafas vazias; Ocarina do Tempo; Bracelete Goron; Manoplas de Ouro; Escama de Ouro; Cartão Gerudo; e as 12 canções (Ninar de Zelda, Epona, Saria, Sol, Tempo, Tempestades, Minueto, Bolero, Serenata, Noturno, Réquiem, Prelúdio) |

Destinos (os mesmos 31 do Hookshot, com mapa de criança e de adulto e o ponto de chegada do jogo): Floresta Kokiri,
Campo de Hyrule, Kakariko, Mercado, Castelo de Hyrule (só criança), Castelo de Ganon por fora (só adulto), Bosque
Perdido, Prado Sagrado, Lago Hylia, Cemitério, Trilha e Cratera da Montanha da Morte, Cidade Goron, Rio, Domínio e
Fonte Zora, Vale Gerudo, Fortaleza Gerudo (só adulto), Deserto Assombrado, Colosso, e a entrada de cada masmorra
(Árvore Deku, Dodongos, Jabu-Jabu, templos da Floresta, Fogo, Água, Sombras e Espírito, Poço, Caverna de Gelo,
Campo de Treino Gerudo, Castelo de Ganon por dentro).

Viajar só de ligar:
- Ligar um destino viaja uma vez. Enquanto ele fica ligado, nada mais. Para ir de novo ao mesmo lugar: desligar,
  voltar ao jogo por uns 2 s (o código só percebe que desligou com o jogo rodando: desligar e religar sem voltar ao
  jogo não conta) e ligar de novo. Trocar para outro destino (desligar um, ligar outro) viaja na hora.
- **Trocar idade** troca uma vez ao ligar, para o destino ligado (não o mapa em que você está, como o Hookshot). Se
  não houver destino ligado, espera um. Para voltar à outra idade: desligar, uns 2 s no jogo, ligar de novo. Ligar um
  destino e o Trocar idade juntos troca a idade e vai para lá (uma viagem só).
- Com base + destino ligados ao abrir o jogo (o `toggles.txt` guarda o que estava ligado), ele viaja assim que a base
  é instalada.

Regras da viagem (as mesmas do Hookshot): no máximo uma a cada 8 s; nada durante uma cena/evento ou com mapa
carregando; destino sem mapa na idade atual (ex.: Fortaleza Gerudo como criança) não vai. Pedida numa hora dessas
(ex.: trocar de destino logo depois de chegar, ou durante uma cena), a viagem fica pendente e vai assim que puder,
enquanto o cheat ficar ligado (desligar cancela). Destino sem mapa na idade, ou o jogo recusando o evento: não vai e
não tenta de novo (até desligar e ligar, ou trocar de destino). A idade é o `Sequence_IsChildhood` do save, como a
cena do Templo do Tempo faz: salvar depois disso grava a idade nova.

## Como funciona
- Para o Atmosphère, o "main" do título é o runtime do Ounce2NX; o jogo fica em memória que o runtime aloca. Cada
  cheat lê `g_b.dst` (achada no runtime pelo gerador, como no Pokopia) e soma 0x20000 (o rtld da 131072) para
  chegar ao main do jogo.
- Código: no fim do .text do main do jogo (main+0x3c461e0..0x3c47000, zeros no arquivo e não usados pelo
  Ounce2NX). A base (1760 bytes) tem um desvio em main+0x2c2172c (atualização de um ator: só age quando é o Link);
  velocidade tem desvios em main+0x935428 e main+0x9354e0. Os outros cheats escrevem módulos pequenos ao lado. A
  área está cheia (sobram 64 bytes, main+0x3c46fc0..0x3c47000; o .text não tem outro trecho zerado), e a base não
  passa de três partes com até ~8 bytes a mais: algo novo precisa tirar algo.
- Todo o equipamento (`payload/allequip.c`) não depende da base: tem o seu próprio desvio em main+0x2c21724 (duas
  instruções antes do da base, na mesma atualização: rodam os dois, cada um com a sua guarda e o seu marcador), o seu
  bloco depois do `mod_fly` (main+0x3c46d38..0x3c46fc0) e a sua lista no fim da página do rodata (main+0x484c100..,
  zeros no arquivo; o Ounce2NX zera a memória dos módulos antes de carregar), gerada de `ALL_EQUIP` e `SONGS` no
  gerador: os nomes que o rodata do jogo já tem são só apontados (`RODATA`, conferido pelo teste estático), os outros
  vão escritos ali. Na caixa postal usa só `MB_AE_TTL` e `MB_AE_STATE` (0x320 e 0x324). Ele só age na atualização do Link, com a bolsa pronta e o save carregado (a contagem da Espada Kokiri
  não é -1, como o "loaded" do Hookshot); dá os itens como o editor de inventário do Hookshot (os mesmos
  `pouch_count`/`OneShotAddOrRemovePouchContent` do `mod_items`) e marca as canções com o setter de flags do jogo
  (`IsGet.<canção>`, o hash MurmurHash3 calculado no gerador). Os cheats renovam `MB_AE_TTL` (150) enquanto ligados; o
  código o desconta a cada atualização do Link e, quando zera, volta o estado a 0 (pode dar de novo na próxima vez).
- Os cheats falam com o código por uma "caixa postal" de 0x3e8 bytes no fim da última página do runtime (depois
  do `.bss`, que o carregador zera e ninguém usa; ocupa os últimos 0x400). O gerador confere que há espaço.
- TTLs (`payload/mb.h`): os cheats contínuos escrevem o seu contador (`MB_TTL`, oito bytes: velocidade, voo, vida,
  rupias, viagem, idade) a cada passada da VM; o núcleo desconta os oito de uma vez a cada atualização do Link, e a
  função vale enquanto o seu for maior que zero (~1 s depois de desligar; viagem e idade 45, ~1,5 s).
- Viajar e trocar idade (`one_shot` em `payload/core.c`), o mesmo esquema do Todo o equipamento: o destino escreve os
  nomes, o seu número (`MB_TV_KEY`, 1..32) e o TTL; o núcleo viaja quando o TTL volta depois de zerar ou o número muda
  (`MB_TV_DONE` guarda o último), e troca a idade quando o TTL dela volta (`MB_AGE_DONE`). Recusa por agora (status 2,
  3, 6, ou 10: sem destino para a troca de idade) deixa pendente; as outras (4, 5, 7, 8) encerram o pedido. Ao mandar,
  copia os nomes do destino para `MB_SENT` e passa essa cópia ao evento (o jogo lê os nomes depois, e o cheat pode
  trocá-los enquanto o mapa carrega). O nome do evento (`Dm_SY_BancChangeGo`) também vem na caixa postal
  (`MB_EVNAME`, escrito pelos destinos): faltava lugar no fim do .text. `MB_STATUS` fica com o resultado de cada
  tentativa (0x1xx viagem, 0x2xx idade).
- Hora e itens continuam por comando (`MB_CMD`, escrito pelo opcode C4 de aperto). Os módulos (hora, voo, vida,
  rupias, itens) não são conferidos pelo núcleo antes de chamar: o próprio cheat só escreve o TTL ou o comando com o
  módulo inteiro na memória (marcador conferido dentro da guarda do jogo).
- Cada escrita no jogo confere antes a instrução seguinte ao ponto (o mesmo que o Pokopia): com outra versão do
  jogo, ou com o jogo ainda não carregado, nada é escrito. Cada bloco só é escrito uma vez (marcador escrito por
  último), e o desvio só é ligado com todas as partes da base no lugar.
- As funções do jogo chamadas são as mesmas que o Hookshot chama (endereços dele menos 0x80020000), com as mesmas
  conferências: evento `Dm_SY_BancChangeGo` com NextBanc/NextStartPos/BootEventName/IsCheckAir para viajar,
  `ExecuteWmSetTime` para a hora, `OneShotAddOrRemovePouchContent` para itens, `change_position` do controlador
  para o voo, `PlayerStatus.MaxLife`/`CurrentRupee` no save em memória.

## O que não entrou
- As ~190 entradas da lista "Travel" do Hookshot: precisam do arquivo de dados dele (posições), que não deve ir para
  cá; os 31 destinos acima vêm da tabela do código do Hookshot.
- Câmera livre: precisa de um segundo gancho na montagem da câmera e matemática de câmera; o voo livre cobre o
  teste de gráficos.
- Multiplicador de dano: o ponto do Hookshot é uma instrução atômica (LSE) que o Ounce2NX reescreve; não dá para
  desviar com segurança.
- Máscaras e o editor completo de inventário (cada item teria que ser um cheat; as listas acima são editáveis em
  `ITEMS` e `ALL_EQUIP`/`SONGS` no gerador). Do editor do Hookshot, o Todo o equipamento deixa de fora: Faca do
  Gigante (a de Biggoron no lugar), Ocarina das Fadas (a do Tempo no lugar), Feijões Mágicos, máscaras, Manoplas de
  Prata e Escama de Prata, bolsas/aljavas menores, carteiras, pedras e medalhões, Pedra da Agonia e fichas de
  Skulltula. As bolsas maiores de Galhos e de Nozes existem no jogo mas não estão na lista do Hookshot: ficaram de fora.
- Todo o equipamento num cheat só: o código (648 bytes) e a lista (416) custam 3 opcodes a cada 8 bytes, e o
  Atmosphère aceita 256 por cheat; deu duas partes (256 + 230).

## Riscos conhecidos (não testado no console)
- Nada disto rodou no Switch ainda: os testes são a VM de cheats do Atmosphère compilada no PC e o código do jogo
  emulado contra um estado de jogo de mentira (ver abaixo). Funções do jogo foram chamadas só como stubs.
- A atualização de atores pode rodar em mais de uma thread: o código pega uma trava na caixa postal (quem não
  consegue, sai) e só faz algo para o ator que é o Link (vtable, componente, recurso "Player").
- Itens: os nomes vêm do editor do Hookshot e existem como pacotes no jogo, mas não foi conferido que cada um
  aparece certo no menu. No Todo o equipamento, 15 nomes não estão no main (Estilingue, Sementes, Flechas, Gancho,
  Longshot, Martelo, Lente, as três magias de Din/Farore/Nayru, Magia, Magia Dupla, Defesa Dupla, Garrafa, Bracelete
  Goron): se o jogo não conhecer um, a contagem dá -1 e ele é pulado. O menu do jogo tem `Armor_Child_Gauntlet_Goron`
  e `Armor_GlassTruth` (as grafias alternativas que o Hookshot também registra); o cheat usa as do editor. As canções
  são marcadas pelo setter que a base já usa para o minimapa; não foi visto se o jogo grava/mostra igual.
- Todo o equipamento: o desvio dele guarda só x8 e x10 (`payload/entry.S` explica: o ponto vem logo depois de uma
  junção em que dois dos três caminhos acabam de chamar uma função, então o jogo não lê ali mais nada que uma chamada
  apaga; o teste estático confere os saltos do .text inteiro para lá). Se o Link for atualizado muito mais de 30 vezes
  por segundo, ou o Atmosphère parar de rodar os cheats por uns segundos com eles ligados, o TTL pode zerar e ele dar
  de novo o que faltar.
- Voo: anda 0,35 por atualização do Link (sem relógio); se o jogo rodar mais lento, o voo também. O analógico, L e R
  do voo e o analógico da velocidade vêm do opcode 8 (botões segurados) da VM.
- Viajar/trocar idade: se o Atmosphère parar de rodar os cheats por mais de ~1,5 s com o jogo rodando (o TTL zera),
  ao voltar ele viaja (ou troca a idade) de novo. Pendente, a viagem espera sem limite enquanto o cheat estiver
  ligado (pedida durante uma cena longa, vai quando ela acabar).
- Os atalhos ZL+ZR+Direita/R3 podem fazer algo no jogo antes (mirar/escudo); se incomodar, mudar `K_*` no gerador.
- O opcode de "aperto" (C4, só no primeiro instante do aperto) existe no Atmosphère desde a 1.9.0 (2025); o console
  tem a 1.12.1 (`package3`, para o HOS 23.0.1). O dmnt lê os botões pela sua própria sessão do hid (os controles
  1-8 e o portátil), sem passar pelo jogo nem pelo runtime do Ounce2NX.

## Testes
Imagem do main: `python3 -I teste/main-plano.py <updates/131072/exefs/main> main.bin` (usa o `tools/host` do
Ounce2NX). Os de emulação usam o `unicorn` do Python.
- `teste/teste-estatico.py main.bin`: palavras originais e guardas dos quatro desvios, o tbnz do desvio da base, a área
  livre zerada, os nomes (`NextBanc`, …) no rodata, a vtable do controlador e que cada função começa ali; para o Todo
  o equipamento, as instruções da junção até o desvio da base e os únicos saltos do .text para ela, o fim da página do
  rodata zerado e a lista cabendo, `Item_` e cada nome de `RODATA` no lugar, e que os nomes escritos não estão no main.
- `teste/vm/build.sh` compila a VM do Atmosphère (`dmnt_cheat_vm.*`, `dmnt_cheat_*.hpp` copiados do código dele) com
  `run.cpp`. `teste/testvm.py <o2n-game.nso> main.bin`: gera os cheats e roda na VM: sem jogo ou com outra versão nada
  é escrito; a base escrita em partes sai igual ao `payload.bin`, com a caixa postal certa e o desvio; nenhuma escrita
  fora da caixa postal, da área livre, do fim da página do rodata e dos quatro pontos; destino, trocar idade e voo só
  ligados escrevem o número do destino (1..32, cada um com os seus nomes e o nome do evento) e os TTLs, sem atalho
  (ZL+ZR+Baixo/Cima/Esquerda não fazem nada); hora e itens no aperto de ZL+ZR+botão; os módulos e os desvios de
  velocidade; sem jogo ou com outra versão, hora, itens, vida, rupias e voo não escrevem comando nem TTL (o módulo não
  está lá); o limite de 1024 opcodes, e que o conjunto ligado no console em 2026-12-20 passa dele (sem a base, cabe). Todo o equipamento: sem jogo, com
  outra versão, ou com a palavra do desvio dele ou a guarda trocadas, nada de desvio (nem escrita fora do bloco e da
  lista); cada parte sozinha não liga o desvio; as duas juntas escrevem o bloco igual ao `payload.bin`, a lista, o
  AE_MBPTR e o desvio de uma vez, e nada mais (nem a área e os campos da base); repetir não escreve de novo; com a base
  antes ou depois, os dois blocos e os dois desvios ficam no lugar; o orçamento (com destino+idade+hora+vida cabe, com
  a base não). (`teste/vm/run.cpp` passou a aceitar escrita no desvio em main+0x2c21724 e no fim da página do rodata.)
- `teste/testemu.py <build ID>` (depois do testvm.py): o código como a VM o deixou roda no unicorn a partir do ponto
  do desvio, com registradores conferidos na volta: os TTLs descontados juntos; viagem ao ligar o destino (argumentos
  do evento, apontando para a cópia em `MB_SENT`), ligado nada mais, outro destino viaja (e a cópia não muda quando o
  cheat troca os nomes), desligado até o TTL zerar e ligado de novo viaja; pedida cedo demais (6), com evento (2) ou
  mapa carregando (3) fica pendente e vai depois; recusada pelo jogo (7) ou sem mapa na idade (4) não tenta de novo;
  troca de idade ao ligar (para o destino ligado, uma vez, valendo como a viagem dele), sem destino espera um (10),
  recusada volta a idade, sem mapa na outra idade não vai; hora, itens, vida, rupias, velocidade nos dois pontos e voo
  (enquanto ligado); nenhuma escrita no .text/rodata do main. Todo o equipamento, a partir do desvio dele (passando depois pelo da base): desligado (TTL 0)
  nada e rearma; outro ator nada (nem desconta o TTL); bolsa não pronta ou sem save (Espada Kokiri -1) nada; ligado,
  conta cada nome (os do rodata e os da lista, com o `Item_` posto) e dá só os que faltam, pulando um desconhecido, com
  o evento montado como o Hookshot, e marca as 12 canções; na mesma atualização a base ainda atende um comando (hora);
  depois nada mais, nem o que foi gasto; desligado até o TTL zerar e ligado de novo, dá só o que falta então;
  registros que o jogo lê depois do ponto preservados.
