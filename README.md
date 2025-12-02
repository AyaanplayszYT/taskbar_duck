# 🦆 Taskbar Duck

> *A delightful animated duck that lives in your Windows taskbar and waddles when you move your mouse!*

![Windows](https://img.shields.io/badge/Windows-10%2F11-0078D6?style=for-the-badge&logo=windows&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.8+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

---

## ✨ Features

- 🎭 **Animated Duck** – Your new desktop companion lives in the system tray
- 🖱️ **Mouse Reactive** – Waddles and animates when you move your mouse
- ⚡ **Speed Sensitive** – Moves faster when you move faster!
- 😴 **Idle Mode** – Rests peacefully when you stop moving
- 📌 **Pinnable** – Pin it to your taskbar for easy access
- 🪶 **Lightweight** – Minimal CPU and memory usage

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

### Use Your Own GIF

Simply replace `duck.gif` in the project folder with any GIF you like! The duck will automatically use your new animation.

**Tips for best results:**
- Use a square GIF (e.g., 64x64 or 128x128)
- Transparent background works best
- Looping animations look smoothest

### Adjust Sensitivity

In `taskbar_duck.py`, you can tweak these values:

```python
# In check_mouse() method:
if delta > 3:  # Lower = more sensitive to movement
    speed = max(80, min(delta * 12, 300))  # Adjust animation speed range
```

---

## 🤝 Contributing

Got ideas to make the duck even better? Feel free to:
- 🐛 Report bugs
- 💡 Suggest features  
- 🔧 Submit pull requests

---

## 📜 License

MIT License - Feel free to use, modify, and share! 

---

<div align="center">

### 🦆 Quack Quack! 

*If you enjoy Taskbar Duck, give it a ⭐!*

</div>
