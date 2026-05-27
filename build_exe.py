"""
Оптимизированный сборщик EXE для нового интерфейса CrystalDPI с поддержкой кастомной иконки
"""
import sys
import os
import subprocess
import shutil

def check_dependencies():
    print("Проверка окружения...")
    for lib in ["PyQt5", "pyinstaller"]:
        try:
            __import__(lib)
            print(f"✓ {lib} найден")
        except ImportError:
            print(f"Установка {lib}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", lib])

def build_exe():
    print("\nЗапуск компиляции PyInstaller...")
    
    # Ресурсы
    datas = [
        ('lists', 'lists'),
        ('bin', 'bin')
    ]
    
    # Добавляем все имеющиеся .bat файлы
    for file in os.listdir('.'):
        if file.endswith('.bat'):
            datas.append((file, '.'))
            print(f"В сборку добавлен конфигурационный скрипт: {file}")

    # Имя файла вашей иконки (должен лежать в корневой папке проекта)
    icon_name = "icon.ico"
    
    # Базовые флаги сборки
    cmd = [
        "pyinstaller",
        "--onefile",
        "--windowed",
        "--name=CrystalDPI",
        "--clean",
        "--noconfirm",
    ]
    
    # Проверяем, существует ли файл иконки, чтобы сборка не упала в случае его отсутствия
    if os.path.exists(icon_name):
        cmd.append(f"--icon={icon_name}")
        print(f"✓ Иконка '{icon_name}' успешно подключена к параметрам сборки.")
    else:
        print(f"⚠ Внимание: Файл '{icon_name}' не найден в папке. Сборка будет выполнена со стандартной иконкой Windows.")

    # Главный исполняемый скрипт всегда идет перед добавлением ресурсов
    cmd.append("app.py")

    # Добавляем в команду пути к встроенным данным
    for src, dst in datas:
        cmd.extend(["--add-data", f"{src}{os.path.pathsep}{dst}"])

    try:
        subprocess.run(cmd, check=True)
        print("\n✓ Сборка завершена!")
        
        if os.path.exists(os.path.join("dist", "CrystalDPI.exe")):
            shutil.copy2(os.path.join("dist", "CrystalDPI.exe"), "CrystalDPI.exe")
            print("✓ Исполняемый файл скопирован в корневую директорию проекта.")
    except Exception as e:
        print(f"✗ Ошибка сборки: {e}")

def cleanup():
    print("\nОчистка временных файлов сборщика...")
    for path in ["build", "CrystalDPI.spec"]:
        if os.path.exists(path):
            if os.path.isdir(path): shutil.rmtree(path)
            else: os.remove(path)
            print(f"✓ Удалено: {path}")

def main():
    print("=" * 60)
    print(" Сборщик EXE компиляций | CrystalDPI Premium ")
    print("=" * 60)
    check_dependencies()
    build_exe()
    cleanup()
    print("\nГотово! Запускайте 'CrystalDPI.exe' из текущей папки.")

if __name__ == "__main__":
    main()