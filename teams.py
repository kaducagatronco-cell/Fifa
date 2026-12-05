# Elencos fictícios: não representam convocações oficiais.
NATIONS='Brasil|Argentina|França|Alemanha|Portugal|Espanha|Inglaterra|Uruguai|Colômbia|Equador|Paraguai|Estados Unidos|México|Canadá|Japão|Coreia do Sul|Austrália|Irã|Marrocos|Senegal|Egito|Tunísia|Argélia|Gana|Costa do Marfim|Noruega|Bélgica|Suíça|Países Baixos|Croácia'.split('|')
NATIONS += 'Escócia|Áustria|Jordânia|Uzbequistão|Catar|Arábia Saudita|Iraque|Nova Zelândia|Cabo Verde|Curaçao|Haiti|Panamá|RD Congo|África do Sul|Tchéquia|Bósnia e Herzegovina|Turquia|Honduras'.split('|')
PLAYERS={}
for t,n in enumerate(NATIONS):
 for i in range(18):
  k=f'{t}:{i}'; PLAYERS[k]={'name':f'{n} {i+1:02}', 'nation':n,'rating':65+(t*7+i*11)%29,'role':'GOL' if i==0 else 'DEF' if i<5 else 'MEI' if i<8 else 'ATA','price':100+(t*7+i*11)%29*20}
def roster(t): return [f'{t}:{i}' for i in range(18)]
