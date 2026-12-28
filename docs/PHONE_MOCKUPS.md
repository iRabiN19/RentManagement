# Phone Screen Mock-ups (text)

Version: 1.0 · 27 December 2026
Use: layout and wording reference for Phase 7 (shell), Phase 8 (pairing state), Phase 14 (real screens). Words come from GLOSSARY.md; numbers always Western digits; money `रु. 12,500` in Nepali and `Rs 12,500` in English.
Example data: Sita, Flat 2B, Mangsir 2082 — bill: rent 9,000 + electricity 50 × 15 = 750 + water 500 + waste 300 = 10,550. Previous reading 1,200, new reading 1,250.

## 1. Home

### Nepali

```
┌─────────────────────────────────────┐
│ गृह                      राम (लगइन)  │
│ अन्तिम सिंक: आज 08:10               │
├─────────────────────────────────────┤
│ बक्यौता जम्मा          रु. 9,550     │
│ यो महिना संकलन        रु. 10,000     │
│ रिडिङ बाँकी                   1      │
├─────────────────────────────────────┤
│ तिर्नुपर्ने (७ दिनभित्र)             │
│  सीता · फ्ल्याट 2B · मंसिर 2082      │
│  बाँकी रकम: 550                   ›  │
├─────────────────────────────────────┤
│ म्याद नाघेको                         │
│  हरि · पसल 1 · कार्तिक 2082          │
│  3 दिन नाघेको · बाँकी 9,000       ›  │
├─────────────────────────────────────┤
│ [ सिंक हुन बाँकी: 2 ]  [अहिले सिंक]  │
├─────────────────────────────────────┤
│     गृह        बक्यौता        सेटिङ  │
└─────────────────────────────────────┘
```

### English

```
┌─────────────────────────────────────┐
│ Home                      Ram (logged in)
│ Last sync: today 08:10              │
├─────────────────────────────────────┤
│ Total outstanding      Rs 9,550     │
│ Collected this month  Rs 10,000     │
│ Readings pending              1     │
├─────────────────────────────────────┤
│ Due soon (within 7 days)            │
│  Sita · Flat 2B · Mangsir 2082      │
│  Balance: 550                     › │
├─────────────────────────────────────┤
│ Overdue                             │
│  Hari · Shop 1 · Kartik 2082        │
│  Overdue by 3 days · Balance 9,000 ›│
├─────────────────────────────────────┤
│ [ Pending sync: 2 ]  [ Sync now ]   │
├─────────────────────────────────────┤
│     Home       Dues        Settings │
└─────────────────────────────────────┘
```

Notes: the pending badge opens the queue (what is waiting, and any "needs review" items). Tapping a list item opens the tenant dues screen.

## 2. Tenant dues

### Nepali

```
┌─────────────────────────────────────┐
│ ‹ पछाडि       सीता          खोज     │
│ फ्ल्याट 2B · फोन 9812345678          │
├─────────────────────────────────────┤
│ मंसिर 2082           आंशिक तिरेको    │
│  भाडा                      9,000    │
│  बिजुली (50 × 15)            750    │
│  पानी                        500    │
│  फोहोर                       300    │
│  ────────────────────────────────   │
│  जम्मा बिल                10,550    │
│  तिरेको                   10,000    │
│  बाँकी रकम                   550    │
│  [ भुक्तानी प्रविष्ट गर्नुहोस् ]      │
├─────────────────────────────────────┤
│ कार्तिक 2082                तिरेको   │
│  जम्मा बिल                 9,800    │
│  बाँकी रकम                     0    │
├─────────────────────────────────────┤
│ पुष 2082            रिडिङ बाँकी      │
│  अहिलेसम्म: भाडा + पानी + फोहोर      │
│  बिजुली: [ रिडिङ प्रविष्ट गर्नुहोस् ] │
└─────────────────────────────────────┘
```

### English

```
┌─────────────────────────────────────┐
│ ‹ Back        Sita          Search  │
│ Flat 2B · Phone 9812345678          │
├─────────────────────────────────────┤
│ Mangsir 2082           Partly paid  │
│  Rent                       9,000   │
│  Electricity (50 × 15)        750   │
│  Water                        500   │
│  Waste                        300   │
│  ────────────────────────────────   │
│  Total bill                10,550   │
│  Paid                      10,000   │
│  Balance                      550   │
│  [ Record payment ]                 │
├─────────────────────────────────────┤
│ Kartik 2082                 Paid    │
│  Total bill                 9,800   │
│  Balance                        0   │
├─────────────────────────────────────┤
│ Poush 2082      Reading pending     │
│  So far: rent + water + waste       │
│  Electricity: [ Enter reading ]     │
└─────────────────────────────────────┘
```

Notes: the current month is on top. A month with electricity ticked but no reading shows `रिडिङ बाँकी` and its bill shows only the known lines. The breakdown lines can be collapsed on small screens; the total and balance always stay visible.

## 3. Enter reading

### Nepali

```
┌─────────────────────────────────────┐
│ ‹ पछाडि   रिडिङ प्रविष्ट गर्नुहोस्    │
│ सीता · फ्ल्याट 2B                   │
├─────────────────────────────────────┤
│ महिना              मंसिर 2082        │
│ पहिलेको रिडिङ      1,200  (स्थिर)   │
│ नयाँ रिडिङ        [ 1250        ]    │
│ खपत युनिट              50           │
│ प्रति युनिट दर      रु. 15           │
│ अनुमानित रकम       रु. 750           │
│ ≈ सिंकपछि अन्तिम हुन्छ                │
├─────────────────────────────────────┤
│ ⚠ नयाँ रिडिङ पहिलेको भन्दा कम हुन     │
│   सक्दैन।                            │
├─────────────────────────────────────┤
│ [ सुरक्षित गर्नुहोस् ]     [ रद्द ]   │
└─────────────────────────────────────┘
```

### English

```
┌─────────────────────────────────────┐
│ ‹ Back       Enter reading          │
│ Sita · Flat 2B                      │
├─────────────────────────────────────┤
│ Month               Mangsir 2082    │
│ Previous reading   1,200  (fixed)   │
│ New reading       [ 1250        ]   │
│ Units used             50           │
│ Rate per unit       Rs 15           │
│ Estimated amount    Rs 750          │
│ ≈ Final after sync                  │
├─────────────────────────────────────┤
│ ⚠ New reading cannot be lower than  │
│   the previous reading.             │
├─────────────────────────────────────┤
│ [ Save ]                 [ Cancel ] │
└─────────────────────────────────────┘
```

Notes: the warning line appears only when the typed value is wrong. "Final after sync" explains that the PC may set a slightly different amount if the rate changed. After saving, the screen returns to the tenant dues screen with the new electricity line marked as estimated and waiting to sync.

## 4. Record payment

### Nepali

```
┌─────────────────────────────────────┐
│ ‹ पछाडि  भुक्तानी प्रविष्ट गर्नुहोस्    │
│ सीता · फ्ल्याट 2B · मंसिर 2082       │
├─────────────────────────────────────┤
│ जम्मा बिल                 10,550    │
│ तिर्ने रकम         [ 10000       ]   │
│ यो महिनापछि बाँकी             550    │
│                                      │
│ + अर्को महिना थप्नुहोस्               │
├─────────────────────────────────────┤
│ भुक्तानी मिति     मंसिर 25, 2082     │
│ विधि             नगद                 │
│ टिप्पणी (चाहिएमा) [           ]      │
├─────────────────────────────────────┤
│ रसिद नम्बर सिंकपछि आउँछ               │
│ [ भुक्तानी सुरक्षित गर्नुहोस् ]  [रद्द] │
└─────────────────────────────────────┘
```

### English

```
┌─────────────────────────────────────┐
│ ‹ Back     Record payment           │
│ Sita · Flat 2B · Mangsir 2082       │
├─────────────────────────────────────┤
│ Total bill                 10,550   │
│ Amount paying      [ 10000       ]  │
│ Balance after this month      550   │
│                                      │
│ + Add another month                 │
├─────────────────────────────────────┤
│ Payment date       Mangsir 25, 2082 │
│ Method             Cash             │
│ Note (optional)    [            ]   │
├─────────────────────────────────────┤
│ Receipt number comes after sync     │
│ [ Save payment ]          [ Cancel ]│
└─────────────────────────────────────┘
```

Notes: "Add another month" adds a second month card (for example an unpaid earlier month plus the current month). The amount typed must fit the month's balance; if it is bigger, the screen asks for another month or a smaller amount. Payment date is entered in BS and stored as AD. After saving, the phone shows `सिंक हुन बाँकी` / "Pending sync" until the next sync, then the receipt number replaces it.

## Layout rules used on all four screens

- Top: back arrow + screen title. One main action per screen, as a full-width button at the bottom.
- Money right-aligned; labels left-aligned; status word on the right of each month card.
- Status colours (same in both languages): paid = green, partly paid / due soon = amber, unpaid = grey, overdue = red, reading pending = blue.
- Sync state is always visible: last sync time, pending count, and the needs-review count when it is above zero.
- Language switch lives in Settings; changing it re-draws the current screen at once.
