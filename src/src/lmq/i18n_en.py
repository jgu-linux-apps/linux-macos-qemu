"""English texts (the source strings in the code are Polish)."""
EN = {
    "Licencja Apple dopuszcza maszyny wirtualne macOS tylko na sprzęcie Apple.":
        "Apple's licence allows macOS virtual machines only on Apple hardware.",
    "Działają inne maszyny: {names}.":
        "Other machines are running: {names}.",
    "Uwaga: działają inne maszyny wirtualne: {names}.":
        "Note: other virtual machines are running: {names}.",
    "Po starcie zostanie ok. {left:.1f} GiB wolnej pamięci.":
        "About {left:.1f} GiB of memory will stay free after the start.",
    "Wybierz…":
        "Choose…",
    "nie ma takiego pliku":
        "file not found",
    "Obrazy dysków":
        "Disk images",
    "Wszystkie pliki":
        "All files",
    "Zamknij":
        "Close",
    "Anuluj":
        "Cancel",
    "Usuń":
        "Remove",
    "Skopiowano":
        "Copied",
    "Nie udało się":
        "Failed",
    "Działa":
        "Running",
    "Wstrzymana":
        "Paused",
    "Zatrzymana":
        "Stopped",
    "Ustawienia":
        "Settings",
    "Ogólne":
        "General",
    "Wygląd":
        "Appearance",
    "Motyw":
        "Theme",
    "Jasny i ciemny według systemu":
        "Light and dark follow the system",
    "System":
        "System",
    "Aurora":
        "Aurora",
    "Język":
        "Language",
    "Zmiana działa po ponownym uruchomieniu":
        "Takes effect after a restart",
    "Systemowy":
        "System",
    "Nowa maszyna":
        "New machine",
    "O programie":
        "About",
    "Zakończ":
        "Quit",
    "Menu":
        "Menu",
    "Maszyny":
        "Machines",
    "wątków":
        "threads",
    "Brak maszyn":
        "No machines",
    "Uruchom":
        "Start",
    "Wyłącz":
        "Shut down",
    "Wymuś zatrzymanie":
        "Force stop",
    "Kończy maszynę od razu, jak wyjęcie wtyczki":
        "Ends the machine at once, like pulling the plug",
    "Dysk systemowy":
        "System disk",
    "Sprzęt":
        "Hardware",
    "Pamięć RAM (GiB)":
        "Memory (GiB)",
    "Usuń maszynę…":
        "Remove machine…",
    "Za mało pamięci":
        "Not enough memory",
    "Zamknij inne programy lub maszyny, albo zmniejsz RAM tej maszyny.":
        "Close other programs or machines, or give this machine less RAM.",
    "Uruchamiam {name}…":
        "Starting {name}…",
    "Wymusić zatrzymanie?":
        "Force stop?",
    "Maszyna zostanie zakończona od razu. Niezapisane dane w macOS przepadną.":
        "The machine ends at once. Unsaved work in macOS is lost.",
    "Usunąć „{name}”?":
        "Remove “{name}”?",
    "Utworzono maszynę {name}":
        "Created machine {name}",
    "Nazwa":
        "Name",
    "Plik .qcow2 rośnie w miarę zapisu":
        "The .qcow2 file grows as it fills",
    "Utwórz":
        "Create",
    "wymagany":
        "required",
    "Uruchom mimo to":
        "Start anyway",
    "Graficzna nakładka na Reims vGPU (reims-ctl): tworzy, uruchamia i zarządza maszynami wirtualnymi macOS z akceleracją GPU. Wszystkie zmiany wykonuje reims-ctl.":
        "A graphical front end for Reims vGPU (reims-ctl): creates, runs and manages GPU-accelerated macOS virtual machines. Every change is made by reims-ctl.",
    "Uszkodzona":
        "Broken",
    "Przerwij":
        "Stop",
    "Pracuję…":
        "Working…",
    "Przerywam…":
        "Stopping…",
    "Gotowe.":
        "Done.",
    "Nie udało się (kod {rc}).":
        "Failed (code {rc}).",
    "Sprawdzenie hosta":
        "Host check",
    "Brak reims-ctl":
        "reims-ctl not found",
    "Ta aplikacja jest nakładką na Reims vGPU (reims-ctl), który tworzy i uruchamia maszyny macOS z akceleracją GPU. Zainstaluj go w terminalu, potem kliknij „Sprawdź ponownie”.":
        "This app is a front end for Reims vGPU (reims-ctl), which creates and runs GPU-accelerated macOS machines. Install it in a terminal, then click “Check again”.",
    "Kopiuj polecenie":
        "Copy command",
    "Sprawdź ponownie":
        "Check again",
    "Nadal nie widzę reims-ctl":
        "Still no reims-ctl",
    "Utwórz pierwszą maszynę macOS. Reims pobierze instalator od Apple albo użyje Twojego obrazu, przygotuje OpenCore i dysk.":
        "Create your first macOS machine. Reims downloads the installer from Apple or uses your image, and prepares OpenCore and the disk.",
    "Karty graficzne":
        "Graphics cards",
    "GPU, które można dać maszynie (reims-ctl gpus).":
        "GPUs a machine can be given (reims-ctl gpus).",
    "Pobrane instalatory":
        "Downloaded installers",
    "Instalatory macOS pobrane od Apple dla nowych maszyn.":
        "macOS installers downloaded from Apple for new machines.",
    "Pamięć":
        "Memory",
    "Wolna pamięć":
        "Free memory",
    "Dostępne {a:.1f} z {t:.1f} GiB. Dla systemu zawsze zostaje {r} GiB.":
        "{a:.1f} of {t:.1f} GiB available. {r} GiB always stays for the system.",
    "Działają maszyny QEMU: {names}.":
        "QEMU machines running: {names}.",
    "Sprawdzam…":
        "Checking…",
    "Nie znaleziono GPU":
        "No GPU found",
    "Nic nie pobrano":
        "Nothing downloaded",
    "Usunąć {name}?":
        "Delete {name}?",
    "Zwolni {size}. Kolejna maszyna z tym macOS pobierze go od nowa.":
        "Frees {size}. The next machine with this macOS downloads it again.",
    "Zamyka macOS jak z menu Apple; po czasie oczekiwania wyłącza maszynę":
        "Shuts macOS down as from the Apple menu; powers the machine off after the timeout",
    "Wznów":
        "Resume",
    "Po zwolnieniu miejsca na dysku hosta":
        "After freeing space on the host's disk",
    "Zmiany działają od następnego startu. Można je zmieniać, gdy maszyna jest wyłączona.":
        "Changes apply from the next start. They can be changed while the machine is off.",
    "Zapisz zmiany":
        "Save changes",
    "Procesory (vCPU)":
        "Processors (vCPU)",
    "Grafika":
        "Graphics",
    "Karta graficzna":
        "Graphics card",
    "Odświeżanie (Hz)":
        "Refresh rate (Hz)",
    "auto":
        "auto",
    "Pełny ekran bez ramki":
        "Borderless full screen",
    "Dźwięk":
        "Sound",
    "Głośnik i mikrofon przez PipeWire":
        "Speaker and microphone through PipeWire",
    "Sieć":
        "Network",
    "Instalator":
        "Installer",
    "Wybierz obraz…":
        "Choose image…",
    "Katalog maszyny":
        "Machine folder",
    "Migawki":
        "Snapshots",
    "Zapisują dysk, zmienne firmware i ustawienia wyłączonej maszyny. Przywrócenie cofa wszystko, co zmieniło się potem.":
        "They keep a stopped machine's disk, firmware variables and settings. Restoring undoes everything that changed since.",
    "Zapisz migawkę…":
        "Take snapshot…",
    "Skrót":
        "Shortcut",
    "Ikona w menu aplikacji GNOME":
        "Icon in the GNOME app menu",
    "Uruchamia tę maszynę jednym kliknięciem, bez otwierania tej aplikacji":
        "Starts this machine with one click, without opening this app",
    "Log QEMU":
        "QEMU log",
    "Konsola szeregowa":
        "Serial console",
    "Nie udało się zapisać":
        "Could not save",
    "Zapisano. Działa od następnego startu.":
        "Saved. Applies from the next start.",
    "bez okna":
        "headless",
    "zajęte":
        "used",
    "brak — maszyna startuje z dysku":
        "none — the machine starts from its disk",
    "Nie da się odczytać ustawień tej maszyny (vm.toml).":
        "This machine's settings (vm.toml) cannot be read.",
    "Maszyna działa we własnym oknie. Zamknięcie tej aplikacji jej nie wyłącza.":
        "The machine runs in its own window. Closing this app does not stop it.",
    "Działa inna maszyna":
        "Another machine is running",
    "Działają już: {names}. Dwie maszyny naraz mogą zabrać całą pamięć.":
        "Already running: {names}. Two machines at once may take all the memory.",
    "Nie udało się uruchomić":
        "Could not start",
    "Zamykam macOS w {name}…":
        "Shutting down macOS in {name}…",
    "Obraz instalatora macOS":
        "macOS installer image",
    "Instalator wysunięty":
        "Installer ejected",
    "Brak migawek":
        "No snapshots",
    "Nie udało się odczytać migawek":
        "Could not read the snapshots",
    "Przywróć":
        "Restore",
    "Usuń migawkę":
        "Delete snapshot",
    "Zapisz migawkę":
        "Take snapshot",
    "Nazwa migawki (puste = data i godzina):":
        "Snapshot name (empty = date and time):",
    "np. przed aktualizacją":
        "e.g. before the update",
    "Zapisz":
        "Save",
    "Migawka":
        "Snapshot",
    "Przywrócić „{s}”?":
        "Restore “{s}”?",
    "Dysk i ustawienia wrócą do stanu z migawki. Wszystko, co zmieniło się potem, przepadnie. Migawka zostaje.":
        "The disk and settings go back to the snapshot. Everything that changed since is lost. The snapshot stays.",
    "Usunąć migawkę „{s}”?":
        "Delete snapshot “{s}”?",
    "Zwolni miejsce, które zajmuje. Tego nie da się cofnąć.":
        "Frees the space it takes. This cannot be undone.",
    "Dodano ikonę „macOS {name}” do menu aplikacji":
        "Added the “macOS {name}” icon to the app menu",
    "Usunięto ikonę z menu aplikacji":
        "Removed the icon from the app menu",
    "(pusto)":
        "(empty)",
    "„Usuń wszystko” kasuje trwale katalog maszyny: dysk z zainstalowanym macOS, migawki, OpenCore i ustawienia ({dir}). Tego nie da się cofnąć.\n\n„Tylko z listy” zostawia pliki na dysku.":
        "“Delete everything” permanently deletes the machine's folder: the disk with macOS installed, snapshots, OpenCore and settings ({dir}). This cannot be undone.\n\n“List only” leaves the files on disk.",
    "Tylko z listy":
        "List only",
    "Usuń wszystko":
        "Delete everything",
    "Nie udało się usunąć":
        "Could not delete",
    "Usunięto {name}":
        "Deleted {name}",
    "Reims przygotuje OpenCore, dysk i sterowniki GPU sam. Licencja Apple dopuszcza maszyny wirtualne macOS tylko na sprzęcie Apple.":
        "Reims prepares OpenCore, the disk and the GPU drivers itself. Apple's licence allows macOS virtual machines only on Apple hardware.",
    "Skąd macOS":
        "macOS source",
    "Wersja macOS":
        "macOS version",
    "Pełny instalator offline":
        "Full offline installer",
    "{gb} GB zamiast ok. 1 GB; instaluje bez sieci":
        "{gb} GB instead of about 1 GB; installs with no network",
    "Obraz instalatora":
        "Installer image",
    "Dysk z macOS":
        "Disk with macOS",
    "wymagany (.qcow2, .img, .vmdk, .vdi)":
        "required (.qcow2, .img, .vmdk, .vdi)",
    "Zostanie skopiowany do katalogu maszyny; oryginał zostaje bez zmian":
        "Copied into the machine's folder; the original stays unchanged",
    "Rozmiar dysku (GB)":
        "Disk size (GB)",
    "automatycznie":
        "automatic",
    "Inne":
        "Other",
    "Nazwa: litery, cyfry, spacja, kropka, myślnik lub podkreślnik (do 40 znaków).":
        "Name: letters, digits, space, dot, dash or underscore (up to 40 characters).",
    "Maszyna o tej nazwie już jest.":
        "A machine with this name already exists.",
    "Wybierz obraz instalatora.":
        "Choose an installer image.",
    "Wybierz dysk z macOS.":
        "Choose a disk with macOS.",
    "{gb} GB":
        "{gb} GB",
    "ok. 1 GB (obraz odzyskiwania; resztę macOS pobierze instalator)":
        "about 1 GB (a recovery image; the installer downloads the rest of macOS)",
    "Pobrać {label} od Apple?":
        "Download {label} from Apple?",
    "reims-ctl pobierze instalator z serwerów Apple: {size}. Pobrany plik zostaje w ~/.local/share/reims-ctl/installers dla kolejnych maszyn (usuniesz go w „Sprawdzenie hosta”).\n\nLicencja Apple dopuszcza maszyny wirtualne macOS tylko na sprzęcie Apple.":
        "reims-ctl downloads the installer from Apple's servers: {size}. The file stays in ~/.local/share/reims-ctl/installers for later machines (delete it in “Host check”).\n\nApple's licence allows macOS virtual machines only on Apple hardware.",
    "Pobierz i utwórz":
        "Download and create",
    "Tworzę {name}":
        "Creating {name}",
    "Wynik „reims-ctl doctor”":
        "“reims-ctl doctor” result",
    "Polecenia z sudo wpisujesz sam w terminalu; przycisk obok kopiuje je.":
        "You run sudo commands yourself in a terminal; the button next to one copies it.",
    "Diagnoza":
        "Diagnosis",
    "GPU i pamięć":
        "GPU and memory",
    "Pobrane":
        "Downloads",
    "Masz niezapisane zmiany ustawień.":
        "You have unsaved settings.",
    "Procesor i pamięć":
        "Processor and memory",
    "Host ma {n} wątków":
        "The host has {n} threads",
    "Dla systemu zawsze zostaje {r} GiB":
        "{r} GiB always stays for the system",
    "Dźwięk i sieć":
        "Sound and network",
    "NAT przez hosta":
        "NAT through the host",
    "Rodzaj grafiki":
        "Graphics type",
    "Okno maszyny":
        "Machine window",
    "Rozdzielczość":
        "Resolution",
    "Ekran":
        "Display",
    "Plik dysku":
        "Disk file",
    "ISO, DMG lub IMG; DMG zostanie zamieniony na obraz w katalogu maszyny. Po instalacji macOS wysuń go, aby maszyna startowała od razu z dysku.":
        "ISO, DMG or IMG; a DMG is converted to an image in the machine's folder. After installing macOS, eject it so the machine starts straight from its disk.",
    "Obecny instalator":
        "Current installer",
    "Wysuń instalator":
        "Eject installer",
    "Po instalacji macOS kliknij „Wysuń instalator”.":
        "After installing macOS, click “Eject installer”.",
    "Dysk":
        "Disk",
    "Log":
        "Log",
    "Usuwanie":
        "Deleting",
    "Można wybrać, czy zostawić pliki maszyny na dysku.":
        "You can choose whether to keep the machine's files on disk.",
    "Więcej":
        "More",
    "Akceleracja GPU i Metal w macOS":
        "GPU acceleration and Metal in macOS",
    "Bez akceleracji, w oknie QEMU":
        "No acceleration, in QEMU's window",
    "Nazwa i źródło":
        "Name and source",
    "Pobierz od Apple":
        "Download from Apple",
    "Mój obraz instalatora":
        "My installer image",
    "Procesor, pamięć, dysk":
        "Processor, memory, disk",
    "Źródło":
        "Source",
    "Można zostawić pliki na dysku":
        "You can keep the files on disk",
    "Najpierw wyłącz maszynę":
        "Shut the machine down first",
    # 0.3.0
    'Za dużo RAM dla VM: komputer ma {total:.1f} GiB; QEMU bierze ok. {extra} GiB ponad RAM maszyny, a dla systemu musi zostać {reserve} GiB.':
        "Too much RAM for the VM: the computer has {total:.1f} GiB; QEMU takes about {extra} GiB beyond the machine's RAM, and {reserve} GiB must stay for the system.",
    'Za mało wolnej pamięci: dostępne {avail:.1f} GiB, VM z QEMU potrzebuje ok. {need:.1f} GiB, a dla systemu musi zostać {reserve} GiB. Bez tego system zaczyna używać swapu, a macOS przestaje reagować na mysz i klawiaturę.':
        'Not enough free memory: {avail:.1f} GiB available, the VM with QEMU needs about {need:.1f} GiB and {reserve} GiB must stay for the system. Without that the system starts swapping and macOS stops responding to the mouse and keyboard.',
    'Otwórz {app}':
        'Open {app}',
    'działa':
        'running',
    'wstrzymana':
        'paused',
    'uszkodzona':
        'broken',
    'zatrzymana':
        'stopped',
    'Ukryj ikonę w zasobniku':
        'Hide the tray icon',
    '{name} zatrzymana':
        '{name} stopped',
    'Maszyna macOS nie działa.':
        'The macOS machine is not running.',
    'Działa: {names}':
        'Running: {names}',
    'Żadna maszyna nie działa':
        'No machine is running',
    'Nie uruchomiono {name}':
        '{name} not started',
    'Nie udało się uruchomić {name}':
        'Could not start {name}',
    'Nie udało się wyłączyć {name}':
        'Could not shut down {name}',
    'Ikona w zasobniku ukryta':
        'Tray icon hidden',
    'Włączysz ją znów w Ustawieniach aplikacji.':
        "Turn it back on in the app's Settings.",
    'Aktualizuj reims-ctl…':
        'Update reims-ctl…',
    'reims-ctl update w terminalu: pobiera i buduje nową wersję Reims':
        'reims-ctl update in a terminal: downloads and builds the new Reims version',
    'Uruchom bez okna':
        'Start without a window',
    'Inne sposoby startu':
        'Other ways to start',
    'Pokaż w terminalu':
        'Show in a terminal',
    'Ekran maszyny bez okna w terminalu (reims-ctl view); Ctrl-] rozłącza':
        "The windowless machine's screen in a terminal (reims-ctl view); Ctrl-] disconnects",
    'Dla systemu zawsze zostaje {r} GiB, a QEMU bierze ok. {q} GiB więcej':
        '{r} GiB always stays for the system, and QEMU takes about {q} GiB more',
    'Port SSH na hoście':
        'SSH port on the host',
    '127.0.0.1:port → SSH w macOS (Zdalne logowanie); 0 = wyłączone':
        '127.0.0.1:port → SSH in macOS (Remote Login); 0 = off',
    'Przekierowania portów':
        'Port forwards',
    'Usługa z macOS dostępna na porcie hosta, np. udostępnianie plików (445) albo serwer WWW. Zmiany działają od następnego startu.':
        'A macOS service reachable on a host port, such as file sharing (445) or a web server. Changes apply from the next start.',
    'Dodaj przekierowanie':
        'Add a forward',
    'Liczba ekranów':
        'Displays',
    'Każdy ekran macOS we własnym oknie':
        'Each macOS display in a window of its own',
    'Klawiatura i mysz':
        'Keyboard and mouse',
    'Gdy okno maszyny jest aktywne, klawiatura (także Super i Alt+Tab) trafia do macOS. Mysz nie jest więziona: wystarczy wyjechać nią z okna.':
        "While the machine's window is active, the keyboard (Super and Alt+Tab too) goes to macOS. The mouse is never held: just move it out of the window.",
    'Ctrl+Alt+Super':
        'Ctrl+Alt+Super',
    'oddaje skróty systemowi, aż znów klikniesz okno maszyny':
        "gives the shortcuts back to the system until you click the machine's window again",
    'Super':
        'Super',
    'to klawisz ⌘ w macOS':
        'is the ⌘ key in macOS',
    'Nic nie reaguje?':
        'Nothing responds?',
    'Najczęściej brakuje pamięci i host używa swapu: zmniejsz RAM maszyny w zakładce Sprzęt albo zamknij inne programy. Ekran postępu instalacji macOS też nie reaguje na mysz — trzeba poczekać.':
        "Most often memory runs short and the host swaps: lower the machine's RAM on the Hardware tab or close other programs. The macOS install progress screen does not take the mouse either — wait for it.",
    'Urządzenia USB':
        'USB devices',
    'Urządzenie dane maszynie należy do macOS, gdy maszyna działa, i wraca do hosta po jej zatrzymaniu. Działa też w trakcie pracy maszyny.':
        'A device given to the machine belongs to macOS while the machine runs, and comes back to the host when it stops. Works while the machine runs, too.',
    'Odśwież':
        'Refresh',
    'Całe dyski hosta':
        "The host's whole disks",
    'Dysk dany maszynie jest dla macOS dyskiem SATA. Dysku, którego używa Linux (zamontowanego, swap, LVM, LUKS), nie da się dać — zapis z dwóch systemów zniszczyłby dane.':
        "A disk given to the machine is a SATA disk to macOS. A disk Linux uses (mounted, swap, LVM, LUKS) can't be given — two systems writing it would destroy its data.",
    'Urządzenia':
        'Devices',
    'Pomoc i naprawa':
        'Help and repair',
    'Raport błędu':
        'Bug report',
    'Pakuje logi, ustawienia i dane hosta do ZIP w Pobranych, do zgłoszenia w reims-vgpu':
        'Zips the logs, settings and host details into Downloads, for a reims-vgpu issue',
    'Odśwież OpenCore':
        'Refresh OpenCore',
    'Tworzy obraz OpenCore z zainstalowanej wersji Reims, z tym samym „Makiem” (po aktualizacji reims-ctl). Tylko gdy maszyna jest wyłączona.':
        'Makes the OpenCore image from the installed Reims version, presenting the same "Mac" (after a reims-ctl update). Only while the machine is off.',
    '{n} ekrany':
        '{n} displays',
    'USB: {u} · dyski: {d}':
        'USB: {u} · disks: {d}',
    'Działa bez okna. macOS się ładuje — „Pokaż w terminalu” pokazuje ekran.':
        'Running without a window. macOS is loading — "Show in a terminal" shows its screen.',
    'Okno maszyny jest otwarte. macOS się ładuje — to trwa zwykle 1–3 minuty.':
        "The machine's window is open. macOS is loading — this usually takes 1–3 minutes.",
    'Nie znaleziono terminala':
        'No terminal found',
    'Uruchom w terminalu:':
        'Run in a terminal:',
    'Brak przekierowań':
        'No forwards',
    'Port hosta {h} → port {g} w macOS':
        'Host port {h} → port {g} in macOS',
    'widoczny w sieci lokalnej':
        'visible on the local network',
    'tylko ten komputer':
        'this computer only',
    'Nowe przekierowanie':
        'New forward',
    'Połączenie z portem hosta trafi do portu w macOS.':
        'A connection to the host port reaches the port in macOS.',
    'Port hosta':
        'Host port',
    'Port w macOS':
        'Port in macOS',
    'Protokół':
        'Protocol',
    'Widoczny w sieci lokalnej':
        'Visible on the local network',
    'Wyłączone: tylko z tego komputera (127.0.0.1)':
        'Off: from this computer only (127.0.0.1)',
    'Dodaj':
        'Add',
    'Nie udało się odczytać urządzeń USB':
        'Could not read the USB devices',
    'klawiatura/mysz — host jej nie użyje, gdy maszyna działa':
        "keyboard/mouse — the host can't use it while the machine runs",
    'nie jest podłączone':
        'not plugged in',
    'Brak urządzeń USB do dania maszynie':
        'No USB devices to give the machine',
    'Dać maszynie „{n}”?':
        'Give "{n}" to the machine?',
    'To klawiatura lub mysz. Gdy maszyna działa, będzie działać tylko w macOS, nie w Linuksie. Wróci do hosta po zatrzymaniu maszyny.':
        'It is a keyboard or mouse. While the machine runs it works only in macOS, not in Linux. It comes back to the host when the machine stops.',
    'Daj maszynie':
        'Give to the machine',
    'Nie udało się odczytać dysków':
        'Could not read the disks',
    'nie jest podłączony':
        'not attached',
    'Brak dysków':
        'No disks',
    'Odświeżyć OpenCore?':
        'Refresh OpenCore?',
    'reims-ctl zastąpi obraz OpenCore maszyny nowym, z tym samym numerem seryjnym „Maca”. Zrób to po aktualizacji reims-ctl albo gdy raport tak radzi.':
        'reims-ctl replaces the machine\'s OpenCore image with a new one with the same "Mac" serial number. Do it after a reims-ctl update or when a report advises it.',
    'Aktualizować reims-ctl?':
        'Update reims-ctl?',
    '„reims-ctl update” pobierze nową wersję z repozytorium, z którego go zainstalowano, i zbuduje go razem z QEMU (to może potrwać). Otworzy się terminal; jeśli poprosi o hasło, wpisujesz je sam. Działające maszyny zostają na starej wersji do następnego startu.':
        '"reims-ctl update" pulls the new version from the repository it was installed from and builds it with its QEMU (this can take a while). A terminal opens; if it asks for a password, you type it yourself. Running machines keep the old version until their next start.',
    'Aktualizuj w terminalu':
        'Update in a terminal',
    'Zasobnik':
        'Tray',
    'Ikona w zasobniku':
        'Tray icon',
    'Lista maszyn, start i wyłączanie z górnego paska, także gdy ta aplikacja jest zamknięta. Powiadomienie, gdy maszyna się zatrzyma.':
        'The machines, start and shut down from the top bar, also while this app is closed. A notification when a machine stops.',
    'Czekam na okno maszyny':
        "Waiting for the machine's window",
    'Maszyna wystartowała':
        'The machine started',
    'Pobieram':
        'Downloading',
    'Przygotowuję OpenCore':
        'Preparing OpenCore',
    'Przygotowuję dysk':
        'Preparing the disk',
    'Uruchamiam QEMU':
        'Starting QEMU',
    'Przygotowuję GPU':
        'Preparing the GPU',
    # 0.3.1
    'Zaznaczone urządzenia dostanie nowa maszyna. Należą do macOS, gdy maszyna działa. Zmienisz to później w zakładce Urządzenia.':
        'The new machine gets the devices you switch on. They belong to macOS while the machine runs. Change it later on the Devices tab.',
    'Nie wszystkie urządzenia przypisano':
        'Not every device was given',
    'Maszyna jest utworzona, ale reims-ctl odmówił części urządzeń. Popraw to w zakładce Urządzenia.':
        'The machine is made, but reims-ctl refused some devices. Fix it on the Devices tab.',
    # 0.3.2
    'Zakończ (maszyny działają dalej)':
        'Quit (machines keep running)',
    "Wspólny folder":
        "Shared folder",
    "Folder na Linuksie":
        "Folder on Linux",
    "Przestań udostępniać":
        "Stop sharing",
    "Dostęp z macOS":
        "Access from macOS",
    "Odczyt i zapis":
        "Read and write",
    "Tylko odczyt":
        "Read only",
    "nie wybrano":
        "none chosen",
    "Tego folderu nie ma: {p}":
        "This folder does not exist: {p}",
    "Nie udostępniaj całego katalogu domowego ani folderów z ustawieniami. Wybierz albo utwórz osobny folder.":
        "Don't share your whole home folder or settings folders. Choose or create a separate folder.",
    "To folder systemowy. Wybierz folder w katalogu domowym albo na dodatkowym dysku.":
        "This is a system folder. Choose a folder in your home folder or on an extra disk.",
    "Nie masz potrzebnych praw do folderu: {p}":
        "You don't have the permissions this folder needs: {p}",
    "Nie można udostępnić folderu":
        "This folder can't be shared",
    "Otwórz folder":
        "Open folder",
    "Kopiuj":
        "Copy",
    "Folder z Linuksa widoczny w macOS. Zmiany działają od następnego startu maszyny. W macOS konfigurujesz go raz, potem podłącza się sam.":
        "A Linux folder that macOS can see. Changes take effect at the machine's next start. You set it up in macOS once, then it connects by itself.",
    "Jeden raz w Terminalu macOS":
        "Once, in the macOS Terminal",
    "Potem folder podłącza się sam przy każdym starcie macOS":
        "After that the folder connects by itself at every start of macOS",
    "Pozwolić macOS na zapis?":
        "Let macOS write?",
    "Udostępnij":
        "Share",
    "Folder nie jest w pełni przygotowany":
        "The folder is not fully ready",
    "macOS będzie mógł zmieniać i usuwać pliki w folderze:\n{p}\n\nAplikacja doda wszystkim użytkownikom prawo zapisu do tego folderu i jego zawartości, bo macOS ma inny numer użytkownika niż Linux.":
        "macOS will be able to change and delete files in the folder:\n{p}\n\nThe app will give all users write access to this folder and its contents, because macOS has a different user number than Linux.",
}
