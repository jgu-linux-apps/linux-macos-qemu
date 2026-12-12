"""English texts (the source strings in the code are Polish)."""
EN = {
    # app / about
    "Tworzy i uruchamia maszyny wirtualne macOS w QEMU/KVM z obrazu, który dostarczasz sam. Pobiera tylko otwarty program rozruchowy OpenCore, za Twoją zgodą.":
        "Creates and runs macOS virtual machines with QEMU/KVM from an image you provide. It downloads only the "
        "open-source OpenCore boot loader, with your consent.",
    "Licencja Apple dopuszcza maszyny wirtualne macOS tylko na sprzęcie Apple.":
        "Apple's licence allows macOS virtual machines only on Apple hardware.",
    # host
    "Brak /dev/kvm: włącz wirtualizację (VT-x / AMD-V) w BIOS-ie.":
        "No /dev/kvm: turn on virtualisation (VT-x / AMD-V) in the BIOS.",
    "Brak dostępu do /dev/kvm: dodaj użytkownika do grupy kvm.":
        "No access to /dev/kvm: add your user to the kvm group.",
    "KVM dostępny": "KVM available",
    "Za dużo RAM dla VM: komputer ma {total:.1f} GiB, a dla systemu musi zostać {reserve} GiB.":
        "Too much RAM for the VM: the computer has {total:.1f} GiB and {reserve} GiB must stay for the system.",
    "Za mało wolnej pamięci: dostępne {avail:.1f} GiB, VM potrzebuje {need:.1f} GiB, a dla systemu musi zostać {reserve} GiB.":
        "Not enough free memory: {avail:.1f} GiB available, the VM needs {need:.1f} GiB and {reserve} GiB must stay "
        "for the system.",
    "Działają inne maszyny: {names}.": "Other machines are running: {names}.",
    "Uwaga: działają inne maszyny wirtualne: {names}.": "Note: other virtual machines are running: {names}.",
    "Po starcie zostanie ok. {left:.1f} GiB wolnej pamięci.":
        "About {left:.1f} GiB of memory will stay free after the start.",
    # common
    "Wybierz…": "Choose…", "nie ma takiego pliku": "file not found", "Obrazy dysków": "Disk images",
    "Wszystkie pliki": "All files", "Zamknij": "Close", "Anuluj": "Cancel", "Usuń": "Remove", "Kopiuj": "Copy",
    "Skopiowano": "Copied", "Nie udało się": "Failed", "Działa": "Running", "Wstrzymana": "Paused",
    "Zatrzymana": "Stopped",
    # prefs
    "Ustawienia": "Settings", "Ogólne": "General", "Wygląd": "Appearance", "Motyw": "Theme",
    "Jasny i ciemny według systemu": "Light and dark follow the system", "System": "System", "Aurora": "Aurora",
    "Język": "Language", "Zmiana działa po ponownym uruchomieniu": "Takes effect after a restart",
    "Systemowy": "System", "Klucz SMC (opcjonalny)": "SMC key (optional)",
    "Tylko gdy Twój OpenCore nie zawiera VirtualSMC. Aplikacja nie dostarcza tego klucza; 64 znaki, przechowywane w ~/.config/linux-macos-qemu z prawami 600.":
        "Only when your OpenCore has no VirtualSMC. The app does not ship this key; 64 characters, stored in "
        "~/.config/linux-macos-qemu with mode 600.",
    "Klucz SMC": "SMC key", "Klucz musi mieć dokładnie 64 znaki ASCII. Nie zapisano.":
        "The key must be exactly 64 ASCII characters. Not saved.",
    "Zapisano.": "Saved.", "Usunięto klucz.": "Key removed.",
    # window
    "Nowa maszyna": "New machine", "O programie": "About", "Zakończ": "Quit", "Menu": "Menu", "Maszyny": "Machines",
    "Utwórz maszynę z obrazu instalatora macOS (.iso, .dmg lub .img). Program rozruchowy OpenCore aplikacja przygotuje sama.":
        "Create a machine from a macOS installer image (.iso, .dmg or .img). The app prepares the OpenCore boot "
        "loader itself.",
    "wątków": "threads", "Brak maszyn": "No machines", "Uruchom": "Start", "Wyłącz": "Shut down",
    "Prosi macOS o wyłączenie (przycisk zasilania)": "Asks macOS to shut down (power button)",
    "Wymuś zatrzymanie": "Force stop", "Kończy maszynę od razu, jak wyjęcie wtyczki":
        "Ends the machine at once, like pulling the plug",
    "Obrazy": "Images",
    "Pliki, które dostarczasz sam. Obraz OpenCore jest otwierany tylko do odczytu.":
        "Files you provide yourself. The OpenCore image is opened read-only.",
    "OpenCore": "OpenCore", "nie wybrano": "not chosen", "Obraz macOS (instalator)": "macOS image (installer)",
    "Podłącz obraz instalacyjny": "Attach the installer image",
    "Wyłącz po instalacji, aby uruchamiać tylko z dysku": "Turn off after installing to boot from the disk only",
    "Dysk systemowy": "System disk", "Sprzęt": "Hardware", "Pamięć RAM (GiB)": "Memory (GiB)",
    "Rdzenie CPU": "CPU cores", "Model CPU": "CPU model", "Własny -cpu": "Custom -cpu",
    "Karta sieciowa": "Network card", "Port SSH na localhost": "SSH port on localhost",
    "Komenda QEMU": "QEMU command", "Dokładnie to zostanie uruchomione (bez powłoki).":
        "Exactly this is run (without a shell).",
    "Log ostatniego startu": "Log of the last start", "Usuń maszynę…": "Remove machine…",
    "istniejący dysk": "existing disk",
    "Maszyna działa w osobnym oknie QEMU. Zamknięcie tej aplikacji jej nie wyłącza.":
        "The machine runs in its own QEMU window. Closing this app does not stop it.",
    "SSH (po włączeniu Zdalnego logowania w macOS):": "SSH (after turning on Remote Login in macOS):",
    "(jeszcze nie uruchamiano)": "(not started yet)", "Nie można uruchomić": "Cannot start",
    "Za mało pamięci": "Not enough memory",
    "Zamknij inne programy lub maszyny, albo zmniejsz RAM tej maszyny.":
        "Close other programs or machines, or give this machine less RAM.",
    "Uruchamiam {name}…": "Starting {name}…", "Wysłano sygnał wyłączenia do macOS": "Sent the shutdown signal to macOS",
    "Wymusić zatrzymanie?": "Force stop?",
    "Maszyna zostanie zakończona od razu. Niezapisane dane w macOS przepadną.":
        "The machine ends at once. Unsaved work in macOS is lost.",
    "ustawienia, zmienne firmware, log": "settings, firmware variables, log",
    " oraz dysk systemowy {path} (wszystko, co zainstalowano w macOS)":
        " and the system disk {path} (everything installed in macOS)",
    "Usunąć „{name}”?": "Remove “{name}”?",
    "Zostaną trwale usunięte: {what}. Tego nie da się cofnąć.\n\nTwoje pliki obrazów (OpenCore, instalator, istniejący dysk) zostaną.":
        "Permanently removed: {what}. This cannot be undone.\n\nYour image files (OpenCore, installer, existing "
        "disk) stay.",
    "Utworzono maszynę {name}": "Created machine {name}",
    # cpu presets
    "Haswell-noTSX (macOS 13+, AVX2)": "Haswell-noTSX (macOS 13+, AVX2)",
    "Penryn (najbardziej zgodny, bez AVX2)": "Penryn (most compatible, no AVX2)",
    "host (szybszy; na AMD wymaga łatek AMD w OpenCore)": "host (faster; on AMD needs AMD patches in OpenCore)",
    "Własny": "Custom",
    # wizard
    "Nazwa": "Name", "Nowy dysk (instalacja z obrazu)": "New disk (install from the image)",
    "Istniejący dysk z macOS": "Existing disk with macOS", "wymagany (.qcow2 lub .img)": "required (.qcow2 or .img)",
    "Obraz macOS (instalator lub recovery)": "macOS image (installer or recovery)",
    "wymagany przy nowym dysku": "required for a new disk", "Istniejący dysk": "Existing disk",
    "Rozmiar nowego dysku (GB)": "New disk size (GB)", "Plik .qcow2 rośnie w miarę zapisu": "The .qcow2 file grows as it fills",
    "Utwórz": "Create", "opcjonalny": "optional", "Podaj nazwę.": "Enter a name.",
    "Wybierz obraz OpenCore.": "Choose an OpenCore image.", "Wybierz istniejący dysk.": "Choose an existing disk.",
    "Wybierz obraz macOS.": "Choose a macOS image.", "Wolne miejsce na dysku: {free} GB.": "Free disk space: {free} GB.",
    "Nie udało się utworzyć maszyny: {err}": "Could not create the machine: {err}",
    # vm
    "Brak QEMU: zainstaluj pakiet qemu-system-x86.": "QEMU is missing: install the qemu-system-x86 package.",
    "Brak firmware OVMF: zainstaluj pakiet ovmf.": "OVMF firmware is missing: install the ovmf package.",
    "Nie wybrano obrazu OpenCore.": "No OpenCore image chosen.",
    "Nie ma pliku OpenCore: {path}": "OpenCore file not found: {path}",
    "Nie ma pliku obrazu macOS: {path}": "macOS image not found: {path}",
    "Nie ma dysku systemowego: {path}": "System disk not found: {path}",
    "Wybrano własny model CPU, ale pole jest puste.": "Custom CPU model chosen, but the field is empty.",
    "Brak qemu-img: zainstaluj pakiet qemu-utils.": "qemu-img is missing: install the qemu-utils package.",
    # 0.0.2: automatic OpenCore
    "Plik {name} jest większy niż oczekiwano.": "The file {name} is larger than expected.",
    "Nie udało się pobrać {name}: {err}": "Could not download {name}: {err}",
    "Suma kontrolna {name} się nie zgadza. Plik odrzucono.": "The checksum of {name} does not match. The file was rejected.",
    "W archiwum brakuje {what}.": "The archive has no {what}.",
    "Podejrzana ścieżka w archiwum: {name}": "Suspicious path in the archive: {name}",
    "Brakuje narzędzi: {tools} (pakiety mtools, dosfstools, fdisk).":
        "Missing tools: {tools} (packages mtools, dosfstools, fdisk).",
    "Najpierw trzeba pobrać OpenCore.": "OpenCore has to be downloaded first.",
    "Obraz macOS jest tylko czytany, nigdy zmieniany.": "The macOS image is only read, never changed.",
    "Obraz macOS (.iso, .dmg, .img)": "macOS image (.iso, .dmg, .img)",
    "Program rozruchowy": "Boot loader",
    "OpenCore uruchamia macOS w maszynie wirtualnej. Aplikacja przygotowuje go sama przy pierwszym starcie.":
        "OpenCore boots macOS in the virtual machine. The app prepares it on the first start.",
    "Automatyczny OpenCore": "Automatic OpenCore", "Zbuduj ponownie": "Rebuild", "Przygotuj teraz": "Prepare now", "Stan": "State",
    "Pokazuj komunikaty startu macOS": "Show macOS boot messages",
    "Tekst zamiast logo; pomaga, gdy start się zatrzymuje": "Text instead of the logo; helps when the boot stops",
    "Własny OpenCore": "Own OpenCore",
    "Gotowy · OpenCore {ver} · model {model} · numer seryjny {serial}":
        "Ready · OpenCore {ver} · model {model} · serial number {serial}",
    "Zostanie pobrany i zbudowany przy pierwszym starcie (ok. {mb:.0f} MB, za Twoją zgodą)":
        "Downloaded and built on the first start (about {mb:.0f} MB, with your consent)",
    "Zostanie zbudowany przy pierwszym starcie": "Built on the first start",
    "Brakuje narzędzi": "Missing tools", "Zainstaluj je poleceniem:": "Install them with:",
    "Pobrać OpenCore?": "Download OpenCore?",
    "Do uruchomienia macOS potrzebny jest program rozruchowy OpenCore. Aplikacja pobierze te pliki z github.com/acidanthera (otwarte oprogramowanie, licencja BSD), sprawdzi ich sumy SHA-256 i zbuduje dysk rozruchowy tej maszyny:\n\n{files}\n\nRazem {mb:.1f} MB. Nic nie jest pobierane od Apple.":
        "macOS needs the OpenCore boot loader. The app downloads these files from github.com/acidanthera (open "
        "source, BSD licence), checks their SHA-256 sums and builds this machine's boot disk:\n\n{files}\n\n"
        "{mb:.1f} MB in total. Nothing is downloaded from Apple.",
    "Pobierz i zbuduj": "Download and build", "Pobieram…": "Downloading…",
    "Buduję dysk rozruchowy…": "Building the boot disk…",
    "Nie udało się przygotować OpenCore": "Could not prepare OpenCore", "OpenCore gotowy": "OpenCore is ready",
    "Wskaż obraz instalatora macOS. Program rozruchowy OpenCore aplikacja przygotuje sama przy pierwszym starcie. Licencja Apple dopuszcza maszyny wirtualne macOS tylko na sprzęcie Apple.":
        "Choose a macOS installer image. The app prepares the OpenCore boot loader on the first start. Apple's "
        "licence allows macOS virtual machines only on Apple hardware.",
    "wymagany": "required", "Rozmiar dysku macOS (GB)": "macOS disk size (GB)", "Zaawansowane": "Advanced",
    "Istniejący dysk z macOS, własny OpenCore": "Existing macOS disk, own OpenCore",
    "Mam już dysk z zainstalowanym macOS": "I already have a disk with macOS installed",
    "Własny obraz OpenCore": "Own OpenCore image", "Zamiast automatycznego": "Instead of the automatic one",
    "KVM ma wyłączone ignorowanie rejestrów MSR, więc macOS restartuje się zaraz po starcie. Wpisz w terminalu (działa do restartu komputera):":
        "KVM does not ignore unknown MSRs, so macOS resets right after the boot starts. Run this in a terminal "
        "(lasts until the computer restarts):",
    "macOS będzie się restartował": "macOS will keep rebooting", "Uruchom mimo to": "Start anyway",
}

# 0.1.0: the Reims vGPU front end
EN.update({
    "Graficzna nakładka na Reims vGPU (reims-ctl): tworzy, uruchamia i zarządza maszynami wirtualnymi macOS z akceleracją GPU. Wszystkie zmiany wykonuje reims-ctl.":
        "A graphical front end for Reims vGPU (reims-ctl): creates, runs and manages GPU-accelerated macOS virtual "
        "machines. Every change is made by reims-ctl.",
    "Uszkodzona": "Broken",
    "Przerwij": "Stop",
    "Pracuję…": "Working…",
    "Przerywam…": "Stopping…",
    "Gotowe.": "Done.",
    "Nie udało się (kod {rc}).": "Failed (code {rc}).",
    "Sprawdzenie hosta": "Host check",
    "Brak reims-ctl": "reims-ctl not found",
    "Ta aplikacja jest nakładką na Reims vGPU (reims-ctl), który tworzy i uruchamia maszyny macOS z akceleracją GPU. Zainstaluj go w terminalu, potem kliknij „Sprawdź ponownie”.":
        "This app is a front end for Reims vGPU (reims-ctl), which creates and runs GPU-accelerated macOS machines. "
        "Install it in a terminal, then click “Check again”.",
    "Kopiuj polecenie": "Copy command",
    "Sprawdź ponownie": "Check again",
    "Nadal nie widzę reims-ctl": "Still no reims-ctl",
    "Utwórz pierwszą maszynę macOS. Reims pobierze instalator od Apple albo użyje Twojego obrazu, przygotuje OpenCore i dysk.":
        "Create your first macOS machine. Reims downloads the installer from Apple or uses your image, and prepares "
        "OpenCore and the disk.",
    "Wynik „reims-ctl doctor”. Polecenia z sudo wpisujesz sam w terminalu.":
        "The result of “reims-ctl doctor”. You run sudo commands yourself in a terminal.",
    "Karty graficzne": "Graphics cards",
    "GPU, które można dać maszynie (reims-ctl gpus).": "GPUs a machine can be given (reims-ctl gpus).",
    "Pobrane instalatory": "Downloaded installers",
    "Instalatory macOS pobrane od Apple dla nowych maszyn.": "macOS installers downloaded from Apple for new machines.",
    "Pamięć": "Memory",
    "Wolna pamięć": "Free memory",
    "Dostępne {a:.1f} z {t:.1f} GiB. Dla systemu zawsze zostaje {r} GiB.":
        "{a:.1f} of {t:.1f} GiB available. {r} GiB always stays for the system.",
    "Działają maszyny QEMU: {names}.": "QEMU machines running: {names}.",
    "Sprawdzam…": "Checking…",
    "Nie znaleziono GPU": "No GPU found",
    "Nic nie pobrano": "Nothing downloaded",
    "Usunąć {name}?": "Delete {name}?",
    "Zwolni {size}. Kolejna maszyna z tym macOS pobierze go od nowa.":
        "Frees {size}. The next machine with this macOS downloads it again.",
    "Zamyka macOS jak z menu Apple; po czasie oczekiwania wyłącza maszynę":
        "Shuts macOS down as from the Apple menu; powers the machine off after the timeout",
    "Wznów": "Resume",
    "Po zwolnieniu miejsca na dysku hosta": "After freeing space on the host's disk",
    "Zmiany działają od następnego startu. Można je zmieniać, gdy maszyna jest wyłączona.":
        "Changes apply from the next start. They can be changed while the machine is off.",
    "Zapisz zmiany": "Save changes",
    "Procesory (vCPU)": "Processors (vCPU)",
    "Grafika": "Graphics",
    "Reims vGPU (akceleracja, Metal)": "Reims vGPU (accelerated, Metal)",
    "VMware SVGA (bez akceleracji)": "VMware SVGA (no acceleration)",
    "Karta graficzna": "Graphics card",
    "Rozdzielczość okna": "Window resolution",
    "Odświeżanie (Hz)": "Refresh rate (Hz)",
    "auto": "auto",
    "Pełny ekran bez ramki": "Borderless full screen",
    "Dźwięk": "Sound",
    "Głośnik i mikrofon przez PipeWire": "Speaker and microphone through PipeWire",
    "Sieć": "Network",
    "Dysk i instalator": "Disk and installer",
    "Instalator": "Installer",
    "Wybierz obraz…": "Choose image…",
    "ISO, DMG lub IMG; DMG zostanie zamieniony na obraz w katalogu maszyny":
        "ISO, DMG or IMG; a DMG is converted to an image in the machine's folder",
    "Wysuń": "Eject",
    "Po instalacji macOS: maszyna startuje wtedy od razu z dysku":
        "After installing macOS: the machine then starts straight from its disk",
    "Katalog maszyny": "Machine folder",
    "Migawki": "Snapshots",
    "Zapisują dysk, zmienne firmware i ustawienia wyłączonej maszyny. Przywrócenie cofa wszystko, co zmieniło się potem.":
        "They keep a stopped machine's disk, firmware variables and settings. Restoring undoes everything that "
        "changed since.",
    "Zapisz migawkę…": "Take snapshot…",
    "Skrót": "Shortcut",
    "Ikona w menu aplikacji GNOME": "Icon in the GNOME app menu",
    "Uruchamia tę maszynę jednym kliknięciem, bez otwierania tej aplikacji":
        "Starts this machine with one click, without opening this app",
    "Log QEMU": "QEMU log",
    "Odśwież": "Refresh",
    "Konsola szeregowa": "Serial console",
    "bez zmian": "unchanged",
    "Nie udało się zapisać": "Could not save",
    "Zapisano. Działa od następnego startu.": "Saved. Applies from the next start.",
    "bez okna": "headless",
    "zajęte": "used",
    "Po instalacji macOS kliknij „Wysuń”.": "After installing macOS, click “Eject”.",
    "brak — maszyna startuje z dysku": "none — the machine starts from its disk",
    "Nie da się odczytać ustawień tej maszyny (vm.toml).": "This machine's settings (vm.toml) cannot be read.",
    "Maszyna działa we własnym oknie. Zamknięcie tej aplikacji jej nie wyłącza.":
        "The machine runs in its own window. Closing this app does not stop it.",
    "Działa inna maszyna": "Another machine is running",
    "Działają już: {names}. Dwie maszyny naraz mogą zabrać całą pamięć.":
        "Already running: {names}. Two machines at once may take all the memory.",
    "Nie udało się uruchomić": "Could not start",
    "Zamykam macOS w {name}…": "Shutting down macOS in {name}…",
    "Obraz instalatora macOS": "macOS installer image",
    "Instalator wysunięty": "Installer ejected",
    "Brak migawek": "No snapshots",
    "Nie udało się odczytać migawek": "Could not read the snapshots",
    "Przywróć": "Restore",
    "Usuń migawkę": "Delete snapshot",
    "Zapisz migawkę": "Take snapshot",
    "Nazwa migawki (puste = data i godzina):": "Snapshot name (empty = date and time):",
    "np. przed aktualizacją": "e.g. before the update",
    "Zapisz": "Save",
    "Migawka": "Snapshot",
    "Przywrócić „{s}”?": "Restore “{s}”?",
    "Dysk i ustawienia wrócą do stanu z migawki. Wszystko, co zmieniło się potem, przepadnie. Migawka zostaje.":
        "The disk and settings go back to the snapshot. Everything that changed since is lost. The snapshot stays.",
    "Usunąć migawkę „{s}”?": "Delete snapshot “{s}”?",
    "Zwolni miejsce, które zajmuje. Tego nie da się cofnąć.": "Frees the space it takes. This cannot be undone.",
    "Dodano ikonę „macOS {name}” do menu aplikacji": "Added the “macOS {name}” icon to the app menu",
    "Usunięto ikonę z menu aplikacji": "Removed the icon from the app menu",
    "(pusto)": "(empty)",
    "„Usuń wszystko” kasuje trwale katalog maszyny: dysk z zainstalowanym macOS, migawki, OpenCore i ustawienia ({dir}). Tego nie da się cofnąć.\n\n„Tylko z listy” zostawia pliki na dysku.":
        "“Delete everything” permanently deletes the machine's folder: the disk with macOS installed, snapshots, "
        "OpenCore and settings ({dir}). This cannot be undone.\n\n“List only” leaves the files on disk.",
    "Tylko z listy": "List only",
    "Usuń wszystko": "Delete everything",
    "Nie udało się usunąć": "Could not delete",
    "Usunięto {name}": "Deleted {name}",
    "Reims przygotuje OpenCore, dysk i sterowniki GPU sam. Licencja Apple dopuszcza maszyny wirtualne macOS tylko na sprzęcie Apple.":
        "Reims prepares OpenCore, the disk and the GPU drivers itself. Apple's licence allows macOS virtual machines "
        "only on Apple hardware.",
    "Skąd macOS": "macOS source",
    "Pobierz instalator od Apple": "Download the installer from Apple",
    "Mój obraz instalatora (.dmg, .img, .iso)": "My installer image (.dmg, .img, .iso)",
    "Wersja macOS": "macOS version",
    "Pełny instalator offline": "Full offline installer",
    "{gb} GB zamiast ok. 1 GB; instaluje bez sieci": "{gb} GB instead of about 1 GB; installs with no network",
    "Obraz instalatora": "Installer image",
    "Dysk z macOS": "Disk with macOS",
    "wymagany (.qcow2, .img, .vmdk, .vdi)": "required (.qcow2, .img, .vmdk, .vdi)",
    "Zostanie skopiowany do katalogu maszyny; oryginał zostaje bez zmian":
        "Copied into the machine's folder; the original stays unchanged",
    "Rozmiar dysku (GB)": "Disk size (GB)",
    "automatycznie": "automatic",
    "Inne": "Other",
    "Uruchom od razu po utworzeniu": "Start right after creating",
    "Nazwa: litery, cyfry, spacja, kropka, myślnik lub podkreślnik (do 40 znaków).":
        "Name: letters, digits, space, dot, dash or underscore (up to 40 characters).",
    "Maszyna o tej nazwie już jest.": "A machine with this name already exists.",
    "Wybierz obraz instalatora.": "Choose an installer image.",
    "Wybierz dysk z macOS.": "Choose a disk with macOS.",
    "Wyłącz „Uruchom od razu” albo zmniejsz RAM.": "Turn off “Start right after creating” or lower the RAM.",
    "{gb} GB": "{gb} GB",
    "ok. 1 GB (obraz odzyskiwania; resztę macOS pobierze instalator)":
        "about 1 GB (a recovery image; the installer downloads the rest of macOS)",
    "Pobrać {label} od Apple?": "Download {label} from Apple?",
    "reims-ctl pobierze instalator z serwerów Apple: {size}. Pobrany plik zostaje w ~/.local/share/reims-ctl/installers dla kolejnych maszyn (usuniesz go w „Sprawdzenie hosta”).\n\nLicencja Apple dopuszcza maszyny wirtualne macOS tylko na sprzęcie Apple.":
        "reims-ctl downloads the installer from Apple's servers: {size}. The file stays in "
        "~/.local/share/reims-ctl/installers for later machines (delete it in “Host check”).\n\nApple's licence "
        "allows macOS virtual machines only on Apple hardware.",
    "Pobierz i utwórz": "Download and create",
    "Tworzę {name}": "Creating {name}",
})

# 0.1.1: tabs
EN.update({
    "Wynik „reims-ctl doctor”": "“reims-ctl doctor” result",
    "Polecenia z sudo wpisujesz sam w terminalu; przycisk obok kopiuje je.":
        "You run sudo commands yourself in a terminal; the button next to one copies it.",
    "Diagnoza": "Diagnosis",
    "GPU i pamięć": "GPU and memory",
    "Pobrane": "Downloads",
    "Masz niezapisane zmiany ustawień.": "You have unsaved settings.",
    "Procesor i pamięć": "Processor and memory",
    "Host ma {n} wątków": "The host has {n} threads",
    "Dla systemu zawsze zostaje {r} GiB": "{r} GiB always stays for the system",
    "Dźwięk i sieć": "Sound and network",
    "NAT przez hosta": "NAT through the host",
    "Rodzaj grafiki": "Graphics type",
    "Okno maszyny": "Machine window",
    "Rozdzielczość": "Resolution",
    "Ekran": "Display",
    "Plik dysku": "Disk file",
    "ISO, DMG lub IMG; DMG zostanie zamieniony na obraz w katalogu maszyny. Po instalacji macOS wysuń go, aby maszyna startowała od razu z dysku.":
        "ISO, DMG or IMG; a DMG is converted to an image in the machine's folder. After installing macOS, eject it so "
        "the machine starts straight from its disk.",
    "Obecny instalator": "Current installer",
    "Wysuń instalator": "Eject installer",
    "Po instalacji macOS kliknij „Wysuń instalator”.": "After installing macOS, click “Eject installer”.",
    "Dysk": "Disk",
    "Log": "Log",
    "Usuwanie": "Deleting",
    "Można wybrać, czy zostawić pliki maszyny na dysku.": "You can choose whether to keep the machine's files on disk.",
    "Więcej": "More",
    "Akceleracja GPU i Metal w macOS": "GPU acceleration and Metal in macOS",
    "Bez akceleracji, w oknie QEMU": "No acceleration, in QEMU's window",
    "Nazwa i źródło": "Name and source",
    "Pobierz od Apple": "Download from Apple",
    "Mój obraz instalatora": "My installer image",
    "Procesor, pamięć, dysk": "Processor, memory, disk",
    "Źródło": "Source",
})

# 0.1.2: delete from the card and the list
EN.update({
    "Można zostawić pliki na dysku": "You can keep the files on disk",
    "Najpierw wyłącz maszynę": "Shut the machine down first",
})
