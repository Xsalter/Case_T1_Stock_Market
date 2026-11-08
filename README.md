## Запуск проекта

### Требования

- Python 3.10+
- Node.js (LTS версия)
Установи Node.js: https://nodejs.org (LTS версию)
Также установи VS Code: https://code.visualstudio.com

Были также установлены пакеты для диаграмм из Node.js: : npm install chart.js@4.4.0 react-chartjs-2@5.2.0

### 1. Запуск бэкенда

```bash
cd Backend
python -m venv venv
source venv/Scripts/activate  # Windows Git Bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Бэкенд будет доступен: http://localhost:8000

### 2. Запуск фронтенда
``` bash
cd Frontend
npm install
npm run dev
```
Фронтенд будет доступен: http://localhost:5173

