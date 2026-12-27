# Mat och inköp i Home Assistant OS

Appen är experimentell. Använd syntetiska testmejl och simulerade tjänster tills format och anslutningar har verifierats. Grocy körs separat.

## Betatest i Home Assistant OS

1. Öppna Inställningar → Appar → Appbutik. Lägg till https://github.com/binbin2000/grocy-ica#beta under arkiv i menyn.
2. Installera Grocy-ICA Beta och vänta på det lokala bygget, starta appen och öppna webbgränssnittet. Visa panelen i sidomenyn om du vill.
3. Börja med standardinställningarna. Inga konton behövs för filimport. Öppna **Testa med fiktiva kvitton** och hämta ett kvitto direkt i appen.
4. Välj fil, förhandsgranska och bekräfta importen. Kontrollera att varuvärdet är oförändrat efter en andra import. Den lokala filgränsen är 2 MB.

## Inställningar

- **store** anger butiksnummer. Standard är 1004219.
- **history_days** anger antalet kalenderdagar inklusive idag i Stockholm. Standard är 365. Antalet avvikelser omfattar alla sparade perioder.
- **imap_host**, **imap_user**, **imap_password** och **imap_alias** aktiverar IMAP-knapparna. Välj ett unikt och stabilt alias per konto. Anslutningen använder TLS på port 993.
- **imap_folder** väljer mapp. **imap_sender** filtrerar avsändare efter hämtning. Använd en liten separat testmapp eftersom hela mappen kan läsas. Förhandsgranskning och import gör separata läsningar.
- **grocy_url** är den separata serverns HTTPS-adress utan /api. **grocy_key** är API-nyckeln. Kontrollknappen läser produkter och enheter. Serverns certifikat måste vara betrott i containern.

Spara och starta om efter ändringar. Appen ansluter bara på begäran. Ingen lagerändring, överföring till ICA eller betalning sker.

## Säkerhetskopiering

Stoppa appen före säkerhetskopiering. Inkludera appens data i en krypterad Home Assistant-säkerhetskopia och förvara återställningsnyckeln säkert. Databasen ligger i /data/history/history.sqlite. Återställ appen med data och jämför antal köp och totalsumma innan du importerar igen. Säkerhetskopior kan innehålla hemligheter.

## Beta 2 – produkter

Ta en säkerhetskopia före uppdatering. Appen migrerar automatiskt lokala kopplingar till databasschema 3. Använd en separat testinstans av Grocy och HTTPS med betrott certifikat. Inga ändringar skickas till Grocy.

1. Öppna Import → Testa med fiktiva kvitton. Välj det extra testet på 99 kr och importera filen.
2. Öppna Produkter → Hämta Grocy-produkter. En huvudprodukt med aktiva barn är en grupp. Välj exempelvis Mjölk › Mellanmjölk om Grocy har den strukturen. En fristående produkt går också att välja.
3. Koppla de två EAN-koderna och de två återstående texterna till samma produkt. För lagerenheten liter använder du faktorn 1,5 för A och 1 för B samt de båda textraderna. Kod A återanvänds på två rader. Fem rader ger totalt sex liter i jämförelsen. Lagersaldot ändras aldrig.
4. Välj Jämför priser. A kostar 16 kr/l, övriga 17 kr/l. Vid omkoppling räknas historiska priser om med senaste kopplingen.
5. Rensa testkvitton tar bort identifierade lokala exempel i aktuell butik. Manuella kopplingar bevaras. En fristående avvikelse från en tidigare dag utan matchande testköp kan ligga kvar.

Kopplingar gäller per butik och källenhet. Okänd EAN kräver godkännande. Utan kod behövs ett eget alias per kvittotext. Om samma text står för olika förpackningar ska den lämnas okopplad tills en unik identifierare finns.

## Beta 3 – öva utan Grocy

Aktivera **demo_mode** i appens konfiguration, spara och starta om. Kontrollera att rubriken visar Demoläge. Här är både Grocy och IMAP frånkopplade även om du redan har fyllt i anslutningsuppgifter.

1. Öppna Import och välj **Läs in testkvittot på 99 kr**. Bekräfta.
2. Öppna Produkter → Visa demoprodukter. Koppla de fyra valen till Mjölk › Mellanmjölk. Använd 1,5 för EAN som slutar på 011 och 1 för övriga.
3. Välj Jämför priser. Förväntat resultat är två rader på 16 kr/liter och tre på 17 kr/liter.

Stäng av demo_mode och starta om för att återgå till ordinarie historik. Demoköp och demokopplingar ligger kvar separat och förs aldrig över. Ladda om panelen efter lägesbyte.

## Beta 4 – inköp

Aktivera demo_mode och starta om. Öppna Inköp. Tryck på förslaget för Mellanmjölk och ändra 7 till 2. Tryck Lägg till. Förslaget visar nu 5 till. Förhandsgranska en testlista eller testkorg och godkänn simuleringen. Ange 1 mottagen förpackning. Kontrollera att 1 finns kvar på listan och 1 i demolagret. Inget skickas till Grocy eller ICA. Testlagret är separat från både kvittohistorik och veckans räkneexempel.

Inköpslistan är lokal i appen. Ordinarie läge och demoläge har separata listor. Listan kan delas med Home Assistant Core via den valfria komponenten grocy_ica. Skapa en separat slumpmässig family_token på minst 32 ASCII-tecken, spara i appens konfiguration och starta om. Använd aldrig Grocys nyckel eller ett HA-token här. Lämna tomt för att stänga åtkomsten. Ingen ny port ska publiceras. Se installationsguiden för komponenten.
