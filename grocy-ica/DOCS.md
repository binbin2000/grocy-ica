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
