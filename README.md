# Room Availability Viewer

This project shows **when a room is free or occupied** through a clean and simple web page.

No coding knowledge is required to use it.

---

## ✅ What this tool does

- Opens a **webpage** automatically
- Shows a **day timeline** with color‑coded time blocks
- **Red** = Busy (reserved)
- **Green** = Free (available)
- Lists all free and busy periods in clear tables
- **Read‑only** (this app does *not* create or change reservations)

---

## 🖥 Requirements

You need **Python 3** installed.

To verify:
```
python3 --version
```

If you see a version (ex: “3.10”), you're ready.

You **must be connected** to one of the following:

- **SIT / SRAS Wi‑Fi** (on site), or
- **GlobalProtect VPN** (if working remotely)

If the room schedule does not load, please check your network connection first.

---

## 🚀 How to start

1. Download or open this project folder
2. Open a terminal in the folder
3. Run:

```
python3 web_reservation.py
```

After a few seconds, your browser should open automatically at:

```
http://127.0.0.1:8000
```

If it doesn’t open, you can type that address manually.

---

## 🗓 Using the Web Page

- Use the **date picker** to choose the day you want
- The timeline shows the full day, from opening to closing hours
- **Free** slots are highlighted clearly
- A list of **free** and **busy** periods is shown on the right

This helps answer the question:
> *“When can I use the room?”*

---

## ⚙️ Where the schedule comes from

This app reuses your existing reservation logic in:

```
reservation.py
```

That file controls:
- Which room is displayed
- The opening and closing time of the day
- The minimum free duration considered “useful”

If you don’t need to change these — **everything works as-is.**

---

## 🛠 Troubleshooting

| Problem | What to do |
|--------|-------------|
| Browser didn’t open | Go to http://127.0.0.1:8000 manually |
| Error about missing modules | Run: `pip install flask` |
| Schedule appears empty | The room might have no reservations that day |
| Internet needed? | Yes, only if your reservation data source is online |

---

## 👍 Notes

- No data is modified — it only **displays** availability
