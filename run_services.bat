@echo off
echo Starting Multilingual AI Platform...

echo Starting Translation Service on port 8010...
start "Translation Service" cmd /c "cd services\translation && python manage.py runserver 8010"

echo Starting Speech Synthesis Service on port 8011...
start "Speech Synthesis Service" cmd /c "cd services\speech_synthesis && python manage.py runserver 8011"

echo Starting Speech Recognition Service on port 8012...
start "Speech Recognition Service" cmd /c "cd services\speech_recognition && python manage.py runserver 8012"

echo Starting React Frontend on port 3001...
start "React Frontend" cmd /c "cd frontend && set PORT=3001 && npm start"

echo All services started!
pause
