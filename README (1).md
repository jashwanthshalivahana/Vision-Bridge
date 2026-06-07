# 👓 Vision Bridge — Smart Specs for the Blind

> An AI-powered assistive vision system that sees the world and describes it — so the people who need it most don't have to miss a thing.

---

## 🌟 What is this?

Vision Bridge is a smart glasses prototype built to help visually impaired people navigate the world more independently. A small camera captures the surroundings in real time, and the system talks back — telling the user who's in front of them, what objects are nearby, and whether something is in their way.

This started as a simple face recognition script. It's grown into something that can recognise people you know, detect everyday objects, estimate how far away things are, and warn you about obstacles — all spoken out loud through the glasses.

The dream is simple: **give blind people a voice for the world around them.**

---

## 🎥 How it works

1. The camera feeds live video into the system
2. Face recognition checks if anyone in frame is a known person
3. Object detection scans for chairs, cars, bottles, people, and 77 other things
4. The system figures out where things are (left, right, ahead) and how far (very close, nearby, a few steps away)
5. Everything gets spoken out loud — *"Hello! Steve is in front of you, nearby"* or *"Warning! Chair on your left"*

---

## ✨ Features

- 🧠 **Face Recognition** — Add photos of friends and family, and the system will greet them by name
- 📦 **Object Detection** — Powered by YOLOv8, detects 80 types of everyday objects in real time
- 📍 **Spatial Awareness** — Tells you whether something is on your left, right, or straight ahead
- 📏 **Distance Estimation** — Estimates how close something is based on how large it appears
- 🚨 **Obstacle Warnings** — Anything large and close gets flagged immediately as a warning
- 🔊 **Natural Speech** — Uses Windows built-in voice engine (SAPI) for clear, reliable audio output
- ⏱️ **Smart Cooldown** — Won't repeat the same announcement every second — only speaks when it's useful
- 🎛️ **Live HUD** — On-screen display showing FPS, speech status, and detected objects (great for testing)
- ⌨️ **Keyboard Controls** — Press `S` to toggle speech, `Q` to quit

---

## 🛠️ Tech Stack

| Tool | Purpose |
|---|---|
| Python 3.13 | Core language |
| OpenCV | Camera feed and video processing |
| face_recognition | Face detection and recognition (powered by dlib) |
| YOLOv8 (Ultralytics) | Real-time object detection |
| Windows SAPI (PowerShell) | Text-to-speech audio output |
| NumPy | Numerical processing |

---

## 🚀 Getting Started

### 1. Clone the repo

```bash
git clone https://github.com/jashwanthshalivahana/Vision-Bridge.git
cd Vision-Bridge
```

### 2. Install dependencies

```bash
C:\Users\YourName\AppData\Local\Programs\Python\Python313\python.exe -m pip install opencv-python face_recognition pyttsx3 numpy ultralytics
```

> **Note:** Use the full path to your Python 3.13 executable to make sure packages go to the right place.

### 3. Add known faces

A `known_faces/` folder will be created automatically when you first run the script. Drop photos in there named after the person:

```
known_faces/
    steve.jpg
    alice.jpg
    divya.jpg
```

One clear photo per person is enough. The system loads all of them at startup.

### 4. Run it

Open the project in PyCharm and hit the **Run** button, or:

```bash
python smart_specs_v2.py
```

The camera window will open. Minimize PyCharm so the window isn't hidden behind it.

---

## ⌨️ Controls

| Key | Action |
|---|---|
| `S` | Toggle speech on / off |
| `Q` | Quit the program |

---

## 📁 Project Structure

```
Vision-Bridge/
│
├── smart_specs_v2.py       # Main script — run this
├── known_faces/            # Add your photos here (auto-created on first run)
│   └── yourname.jpg
├── yolov8n.pt              # YOLOv8 model (auto-downloaded on first run)
└── README.md               # You're reading this
```

---

## 🔮 What's next?

This is still a prototype running on a laptop webcam. The roadmap for the real smart glasses includes:

- [ ] Raspberry Pi / Jetson Nano integration for a wearable form factor
- [ ] Lightweight camera module embedded into glasses frame
- [ ] Bone conduction speaker so audio doesn't block ambient sound
- [ ] Currency note detection
- [ ] Text reading (OCR) — read signs, menus, labels out loud
- [ ] Emotion detection — tell the user if someone is smiling or looks concerned
- [ ] GPS integration for outdoor navigation assistance
- [ ] Offline mode — everything runs on-device, no internet needed

---

## 🙋 Why I built this

Millions of people around the world live with visual impairments, and the assistive technology available to them is either too expensive, too complicated, or too limited. I wanted to build something that's affordable, open source, and actually useful in daily life.

Vision Bridge is my attempt at that. It's not perfect yet — but it's a start, and every feature added brings it closer to something that could genuinely change someone's life.

---

## 🤝 Contributing

Got ideas? Found a bug? Want to add a feature? Pull requests are very welcome. Open an issue first to discuss what you'd like to change.

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).

---

*Built with purpose. For the people who deserve to see the world — in their own way.*
