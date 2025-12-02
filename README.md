# 🦆 Taskbar Duck

> *A delightful animated duck that lives in your Windows taskbar and waddles when you move your mouse!*

![Windows](https://img.shields.io/badge/Windows-10%2F11-0078D6?style=for-the-badge&logo=windows&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.8+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

---

## ✨ Features

- 🎭 **Animated Duck(s)** – One or many companions can live in the system tray
- 🖱️ **Click Interactions** – Give the pet a boop to trigger special reactions
- 💬 **Random Messages** – Occasional motivational tips arrive via tooltips
- ⏰ **Break Scheduler** – Gentle reminders to stretch and hydrate
- 📊 **Activity Tracker** – Logs how much you've moved the mouse today
- 🌙 **Day/Night Mode** – Automatically swap GIFs based on the time of day
- 🎮 **Mini Games** – Launch a quick click-speed game right from the tray
- 👥 **Multiple Pets** – Summon extra companions or run in desktop-pet mode
- 🚀 **Start with Windows** – Optional auto-start toggle in settings
- 🎨 **Custom Themes** – Light, dark, or auto theme for the settings window

---

## 🚀 Quick Start

### Prerequisites

Make sure you have Python 3.8+ installed, then install the required packages:

```bash
pip install PySide6 pywin32
```

### Run the Duck!

```bash
python taskbar_duck.py
```

That's it! 🎉 Look for the duck in your system tray (click the `^` arrow near the clock if you don't see it).

---

## 🆕 What’s New

- **Click Interactions** – Left-click the tray pet to trigger unique animations or instantly launch the built-in mini game.
- **Random Messages** – Enable surprise reminders (hydration, posture, kudos) with a configurable interval.
- **Break Scheduler** – Pick an interval and get a gentle nudge to step away.
- **Activity Tracker** – Track daily mouse movement totals and review the last week directly from the tray menu.
- **Day/Night Mode** – Assign separate GIFs and switch times to automatically change the pet’s vibe.
- **Mini Games** – Launch the “Duck Dash” click-speed challenge from the tray anytime.
- **Multiple Pets & Desktop Mode** – Add as many tray companions as you like or let a gif roam the desktop in a frameless window.
- **Startup Toggle** – Flip a switch to register/unregister the pet with Windows startup.
- **Custom Themes** – Choose light, dark, or auto theme for the settings window.

All of these options live on the refreshed Settings window (right-click the tray icon → **Settings**).

---

## 📌 Pin to Taskbar

Want your duck always visible? 

1. Click the `^` arrow in your taskbar (near the clock)
2. Find the duck icon in the hidden icons
3. **Drag it** onto the taskbar to pin it!

---

## 🎮 How It Works

| Mouse State | Duck Behavior |
|-------------|---------------|
| 🖱️ Moving | Waddles with animation! |
| 🖱️ Moving Fast | Waddles FASTER! |
| ⏸️ Stopped | Rests on first frame |

---

## 🛠️ Customization

### Use Your Own GIFs

Drop GIFs into the `gifs/` folder (or add them via the **Add Custom Pet** button). They immediately appear in the settings window for:

- Primary pet selection
- Day/Night assignments
- Companion list (multiple pets)

Square, looping GIFs at 64–160 px with transparent backgrounds look best.

### Settings Window Highlights

- **Pet Tab** – Choose the base pet, tune animation speed/sensitivity, manage companions, and resize the tray icon.
- **Behavior Tab** – Toggle click reactions, random tips, day/night mode, and configure the desktop pet (size + speed).
- **Wellness Tab** – Enable break reminders, set intervals, turn on the activity tracker, and allow/disable mini games.
- **Appearance Tab** – Switch between light/dark/auto theme and toggle “Start with Windows.”

### Desktop Pet Mode

Enable **Desktop Pet** on the Behavior tab to spawn a frameless always-on-top friend that wanders around your monitor. Configure its size/speed to match your vibe.

### Startup Toggle

Flip the **Launch with Windows login** checkbox to register/unregister the pet in `HKCU/Software/Microsoft/Windows/CurrentVersion/Run`. No manual registry editing required.

---

## 📜 License

MIT License - Feel free to use, modify, and share! 

---

<div align="center">

### 🦆 Quack Quack! 

*If you enjoy Taskbar Duck, give it a ⭐!*

</div>
