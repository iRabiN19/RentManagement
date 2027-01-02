# Nepali Glossary (Tenancy, Rent and App Terms)

Version: 1.0 · 27 December 2026
Use: this is the single word list for the Nepali interface, receipts and reports (rules W-01 to W-10 in DECISIONS.md).
Short version for current app labels: `docs/NEPALI_GLOSSARY.md`.
Columns: **English** (term as used in English UI and code) · **नेपाली** (as shown on screen) · **Say** (romanised, for talking to tenants and users) · **Note**.
A row marked **check** is a proposed word the owner should confirm before Phase 12. Changing a word here changes it everywhere, because every screen reads from the text dictionary (`rentcore/messages.py`).

## 1. People and places

| English | नेपाली | Say | Note |
|---|---|---|---|
| Landlord / property owner | घरबेटी | gharbetī | **check**: formal alternative घरधनी |
| Tenant | भाडावाल | bhāḍāwāl | |
| Former tenant | पूर्व भाडावाल | pūrva bhāḍāwāl | |
| User (app login) | प्रयोगकर्ता | prayogkartā | |
| Property | सम्पत्ति | sampatti | Everyday word is घर; use सम्पत्ति as the module name |
| House | घर | ghar | |
| Flat | फ्ल्याट | phlyāṭ | Loanword |
| Shop | पसल | pasal | |
| Unit | युनिट | yuniṭ | **check**: alternative इकाइ (formal); युनिट is what people say |
| Floor | तला | talā | e.g. पहिलो तला |
| Address | ठेगाना | ṭhegānā | |
| Emergency contact | आपतकालीन सम्पर्क | āpatkālīn samparka | |
| Emergency contact name | आपतकालीन सम्पर्क व्यक्ति | | |
| Phone | फोन | phon | |
| Alternate phone | वैकल्पिक फोन | vaikalpik phon | |
| ID type | परिचयपत्रको किसिम | parichayapatrako kisim | e.g. नागरिकता, राष्ट्रिय परिचयपत्र |
| ID number | परिचयपत्र नम्बर | | |

## 2. Agreement, rent and bill

| English | नेपाली | Say | Note |
|---|---|---|---|
| Rental agreement | भाडा सम्झौता | bhāḍā samjhautā | "Agreement" alone = सम्झौता |
| Start date | सुरु मिति | suru miti | |
| End date | अन्त्य मिति | antya miti | Only used when an agreement is ended |
| Monthly rent | मासिक भाडा | māsik bhāḍā | |
| Rent due day (BS day) | भाडा तिर्ने गते | bhāḍā tirne gate | e.g. हरेक महिनाको ५ गते |
| Due date | तिर्नुपर्ने मिति | tirnuparne miti | |
| Security deposit | धरौटी | dharaūṭī | |
| Monthly bill | मासिक बिल | māsik bil | Loanword (W-06) |
| Rent change | भाडा परिवर्तन | bhāḍā parivartan | |
| Reason | कारण | kāraṇ | |
| Notes | टिप्पणी | ṭippaṇī | |
| Opening balance (owes) | सुरुको बाँकी | suruko bākī | When the tenant already owes at start |
| Advance credit (paid ahead) | अग्रिम जम्मा | agrim jammā | **check**: alternative अग्रिम रकम |
| Terminate agreement | सम्झौता अन्त्य गर्नुहोस् | | |

## 3. Status words for a month's bill (fixed by W-07)

| English | नेपाली | Say | Note |
|---|---|---|---|
| Paid | तिरेको | tireko | |
| Partly paid | आंशिक तिरेको | āṃśik tireko | |
| Unpaid | नतिरेको | natireko | |
| Due soon (not yet due, within N days) | तिर्नुपर्ने | tirnuparne | |
| Overdue | म्याद नाघेको | myād nāgheko | |
| Overdue by X days | X दिन नाघेको | | Western digits: 3 दिन नाघेको |
| Paid with discount | छुटसहित तिरेको | chhuṭsahit tireko | |
| Reading pending | मिटर रिडिङ बाँकी | | Shown on electricity months with no reading |
| Vacant (unit) | खाली | khālī | |
| Occupied (unit) | भाडामा दिइएको | bhāḍāmā diieko | **check**: alternative भरिएको |
| Active | सक्रिय | sakriya | |
| Inactive / archived | निष्क्रिय | niṣkriya | W-09 |
| Outstanding (total owed) | बक्यौता | bakyautā | |
| Balance (remaining amount) | बाँकी रकम | bākī rakam | |

## 4. Payments and money

| English | नेपाली | Say | Note |
|---|---|---|---|
| Payment | भुक्तानी | bhuktānī | |
| Record payment | भुक्तानी प्रविष्ट गर्नुहोस् | | **check**: alternative भुक्तानी लेख्नुहोस् (more everyday) |
| Partial payment | आंशिक भुक्तानी | | |
| Advance payment | अग्रिम भुक्तानी | | Rent paid for a future month |
| Payment date | भुक्तानी मिति | | |
| Cash | नगद | nagad | The only method in v1 |
| Receipt | रसिद | rasid | |
| Receipt number | रसिद नम्बर | | |
| Total | जम्मा | jammā | |
| Amount | रकम | rakam | |
| Discount | छुट | chhuṭ | |
| Waiver | माफी | māphī | |
| Give discount / waiver | छुट/माफी दिनुहोस् | | |
| Void (payment or discount) | अमान्य गर्नुहोस् | amānya garnuhos | W-10; the record stays, marked अमान्य |
| Cancel | रद्द गर्नुहोस् | radda garnuhos | W-10 |
| Received by (person taking cash) | रकम बुझ्ने | rakam bujhne | Printed on the receipt before the receiver's name |
| Rupees | रुपैयाँ (रु.) | rupaiyāṃ | Display: `रु. 12,500` |
| Duplicate copy | प्रतिलिपि | pratilipi | Printed on a reprinted receipt |

## 5. Electricity, water and waste

| English | नेपाली | Say | Note |
|---|---|---|---|
| Electricity charge | बिजुली महसुल | bijulī mahasul | |
| Meter reading | मिटर रिडिङ | miṭar riḍiṅ | Loanword (W-06) |
| Previous reading (old units) | पहिलेको रिडिङ | pahileko riḍiṅ | |
| New reading (new units) | नयाँ रिडिङ | nayāṃ riḍiṅ | |
| Units used (consumption) | खपत युनिट | khapat yuniṭ | = नयाँ − पहिलेको |
| Rate per unit | प्रति युनिट दर | prati yuniṭ dar | Settings: default Rs 15 |
| Enter reading | रिडिङ प्रविष्ट गर्नुहोस् | | |
| Correct reading | रिडिङ सच्याउनुहोस् | | Desktop only; reason required |
| Water charge | पानी महसुल | pānī mahasul | |
| Waste collection charge | फोहोर महसुल | phohor mahasul | |
| Other charges | अन्य महसुल | anya mahasul | |

## 6. Reports, dashboard and settings

| English | नेपाली | Say | Note |
|---|---|---|---|
| Dashboard | ड्यासबोर्ड | ḍyāsborḍ | Loanword (W-06) |
| Report | प्रतिवेदन | prativedan | |
| Monthly collection report | मासिक भाडा संकलन प्रतिवेदन | | |
| Outstanding dues list | बक्यौता सूची | | |
| Tenant payment history | भाडावालको भुक्तानी इतिहास | | |
| Yearly summary | वार्षिक सारांश | | BS year: Baishakh to Chaitra |
| Upcoming dues | आउँदो बक्यौता | | |
| Overdue list | म्याद नाघेका भुक्तानी | | |
| Monthly summary | मासिक सारांश | | |
| Settings | सेटिङ | seṭiṅ | Loanword |
| Language | भाषा | bhāṣā | नेपाली / English |
| Calendar | पात्रो | pātro | BS / AD toggle label: वि.सं. / ई.सं. |
| Devices | जोडिएका मोबाइल | | "Connected phones" |
| Backup | ब्याकअप | byākap | Keep the loanword; help text explains it |
| Restore | रिस्टोर | risṭor | |
| Sync | सिंक | siṅk | |
| Sync now | अहिले सिंक गर्नुहोस् | | |
| Pending sync | सिंक हुन बाँकी | | |
| Needs review | जाँच्नुपर्ने | | Items the server could not accept |

## 7. Buttons and common words

| English | नेपाली | Note |
|---|---|---|
| Save | सुरक्षित गर्नुहोस् | |
| Add / New | थप्नुहोस् | |
| Edit | सम्पादन गर्नुहोस् | |
| Close | बन्द गर्नुहोस् | |
| Cancel | रद्द गर्नुहोस् | |
| Back | पछाडि | |
| Search | खोज्नुहोस् | |
| Print | प्रिन्ट गर्नुहोस् | |
| Export | निकाल्नुहोस् | |
| Log in | लगइन गर्नुहोस् | |
| Log out | लगआउट गर्नुहोस् | |
| Username | प्रयोगकर्ता नाम | |
| Password | पासवर्ड | |
| Change password | पासवर्ड परिवर्तन गर्नुहोस् | |
| Connect mobile device | मोबाइल जोड्नुहोस् | Shows the QR |
| Reconnect | फेरि जोड्नुहोस् | After the PC's Wi-Fi address changes |
| Remove device | यो मोबाइल हटाउनुहोस् | Means revoke access |

## 8. Calendars and dates

| English | नेपाली | Note |
|---|---|---|
| Date | मिति | |
| Today / Yesterday / Tomorrow | आज / हिजो / भोलि | |
| BS year | साल / वि.सं. | We write years in Western digits: 2082 |
| AD year | ई.सं. | 2025 |
| Baishakh | बैशाख | Month names: बैशाख, जेठ, असार, साउन, भदौ, असोज, कार्तिक, मंसिर, पुस, माघ, फागुन, चैत |
| Jestha | जेठ | |
| Ashadh | असार | |
| Shrawan | साउन | |
| Bhadra | भदौ | |
| Ashwin | असोज | |
| Kartik | कार्तिक | |
| Mangsir | मंसिर | The calendar library may spell it मङ्सिर; our screen text uses मंसिर |
| Poush | पुस | |
| Magh | माघ | |
| Falgun | फागुन | |
| Chaitra | चैत | |
| Sunday … Saturday | आइतबार, सोमबार, मंगलबार, बुधबार, बिहिबार, शुक्रबार, शनिबार | |

## 9. Receipt and report headings (Nepali default)

| Position | Text |
|---|---|
| Title | भाडा रसिद |
| Receipt number | रसिद नम्बर |
| Date line | मिति: 2082-08-25 (वि.सं.) / 2025-12-11 (ई.सं.) |
| Landlord block | घरबेटी / ठेगाना / फोन |
| Tenant line | भाडावाल |
| Unit line | सम्पत्ति / युनिट |
| Month line | महिना: मंसिर 2082 |
| Breakdown lines | भाडा / बिजुली महसुल (खपत युनिट × दर) / पानी महसुल / फोहोर महसुल / छुट |
| Total line | जम्मा भुक्तानी |
| Method line | भुक्तानी विधि: नगद |
| Received by line | रकम बुझ्ने |
| Void / duplicate mark | अमान्य / प्रतिलिपि |

## 10. How to change a word

1. Agree the new Nepali word with the owner (Agent 1 asks, owner confirms).
2. Change it in this file, then in `rentcore/messages.py` during Phase 12.
3. Add a row to DECISIONS.md only if the choice changes a rule (for example a status word).
4. Records already printed are not reprinted automatically; a new receipt or report uses the new word.
