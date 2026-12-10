# UI/UX Brief: Shikayat Saathi

Author: Maryam Sohail Ahmed | Version: 1.0 (MVP)

## 1. Design principles

- Simple aur Urdu-friendly: labels Roman Urdu + English mix mein.
- Kam typing: sample complaints ready milti hain, sawal sirf zaroori ho to.
- Trust-building: official source link aur verified date har plan ke sath.
- Transparency: agent trace tab mein har agent ka decision nazar ata hai.
- Honest states: out-of-scope, needs-review aur template mode wazeh likhe hain.

## 2. Screens

### New Complaint (home)

- Green hero banner: naam aur ek line mein maqsad.
- Letter mode caption: LLM polish ON ya template mode.
- Sample selector (bijli, internet, banking) demo ke liye.
- Bara text area: "Aap ki shikayat kya hai?"
- Tone radio: polite / firm.
- Primary button: "Agents chalao".

### Clarification state

- Card mein wazeh likha hai ke graph ruk gaya hai aur jawab par aage
  barhega (human-in-the-loop).
- Ek combined sawal, jawab ka text field, "Jawab bhejein" button.

### Result

- Metric cards: Category, Company, Severity, Level.
- Roman Urdu summary info box.
- Tabs:
  1. **Complaint Letter**: draft method + critic status, letter text,
     download .txt aur poora pack .md.
  2. **Action Plan + Checklist**: bhejna kahan hai, official source,
     numbered steps, evidence checkboxes, escalation ladder.
  3. **Agent Trace**: agent, decision aur time (ms) ki table.
- "Case save karein" button; save honay par Case ID ke sath success message.

### My Cases

- Cases table: ID, date, category, company, severity, level, status, authority.
- Case select karke summary, original shikayat aur letter.
- Escalate button (level 1 se 2), status update dropdown.
- Escalation history list.

### How It Works

- 9 agents ki simple Roman Urdu explanation.
- Disclaimer warning box.

## 3. Visual style

- Green gradient hero (#0b5d3b to #12805c), white text.
- Light card backgrounds, rounded corners, zyada whitespace.
- Koi placeholder image ya fake claim nahi; jo screen par hai wohi chalta hai.

## 4. Accessibility

- Bara readable font (Streamlit default), high contrast hero.
- Buttons ke labels action wazeh karte hain.
- Error messages friendly Roman Urdu mein ("Thodi tafseel likhein...").

## 5. Empty and error states

- Bohat choti input: error, agents nahi chalte.
- Out-of-scope: warning box mein wajah aur sahi idaray ki taraf ishara.
- Critic issues reh jayein: needs-review warning letter ke upar.
- Koi saved case na ho: My Cases mein guidance message.
