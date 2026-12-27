# Grocy-ICA Beta 4 i Home Assistant OS

## Testa utan Grocy

1. Ta en säkerhetskopia och uppdatera befintliga Grocy-ICA Beta via appbutiken. Kontrollera om det finns uppdateringar om versionen inte syns. Behåll arkivet https://github.com/binbin2000/grocy-ica#beta.
2. Aktivera demo_mode, spara och starta om appen.
3. Öppna Inköp. Prova förslaget med sju förpackningar. Ändra till två, lägg till och kontrollera att förslaget blir fem. Förhandsgranska både lista och korg. Inga beställningar kan skickas.
4. Bekräfta en förpackning under Simulerad mottagning. Kontrollera listan och demolagret. Rensa testkvitton påverkar endast kvittoexemplen.

## Valfri integration för sensorer och inköpslista

1. Skapa en unik slumpmässig nyckel i en lösenordshanterare, exempelvis 48 bokstäver och siffror. Ange samma nyckel i appens family_token och senare i integrationen. Återanvänd aldrig andra nycklar. Starta om appen.
2. Kopiera mappen custom_components/grocy_ica från arkivet till /config/custom_components/grocy_ica i Home Assistant. Kontrollera att manifest.json ligger direkt i mappen. Starta om Home Assistant Core.
3. Öppna Inställningar → Enheter och tjänster → Lägg till integration → Grocy-ICA. Använd appens interna värdnamn från informationssidan, exempelvis xxxxxxxx-grocy-ica-beta, utan protokoll eller port. Understreck i appens ID ersätts med bindestreck. Ange familjenyckeln.
4. Kontrollera att fem sensorer, en knapp och todo.grocy_ica_inkop visas. Använd kortet Att göra-lista för att lägga till och bocka av. Uppgifter uppdateras varje minut eller via knappen. Öppna fliken Inköp igen för att hämta ändringar i appen.
5. Ändra inte demonstrationsläge medan listan redigeras. Uppdatera integrationen och ladda om panelen efter byte. Ta bort och lägg till integrationen på nytt vid nyckelbyte.

Använd endast i ett betrott internt Supervisor-nät. Den separata nyckeln ger tillgång till köpsummor, antal avvikelser och läsning samt ändring av den lokala inköpslistan. Den ger ingen åtkomst till kvittorader, administratörspanel eller överföringar. Trafiken mellan Core och appen går med HTTP internt på port 8099. Exponera aldrig porten via proxy, LAN eller internet. Kopplingen till separat Grocy kräver fortsatt HTTPS. Lämna family_token tom om andra appar i nätet inte är betrodda. Skydda lagrade nycklar och säkerhetskopior.

Komponenten använder Home Assistants egna åtgärder todo.add_item, todo.update_item och button.press. Händelsen grocy_ica_changed innehåller endast orders, reviews och demo. Den skickas när en uppdatering visar en förändring. Denna version tillhandahåller en lokal lista och synkar inte med Grocy. HACS-distribution från huvudgrenen återstår.
