# Функциональные тесты Small TV ESP32-C2

Short BSS Max Idle IE correction and 15,435 cross-image RV32 executions:
[WIFI_BSS_LENGTH.md](WIFI_BSS_LENGTH.md).

Offline production JPEG dependency и проверки повреждённых исходников/сборочного
кэша описаны в [JPEG_DEPENDENCY_BUILD.md](JPEG_DEPENDENCY_BUILD.md). Компиляция
adapter modules не означает включение нового декодера в UI/upload.
В обычный native gate включён [JPEG privacy contract](JPEG_PRIVACY.md): metadata
между scans, границы буфера, truncation, I/O и остановки проверяются отдельно от
entropy decoding. Реальный upload finish использует этот модуль.

## HTTP-дедлайны при медленной эмуляции

`qemu_http.py` измеряет photo HTTP в гостевом времени, сохраняя исходный
20-секундный предел фототеста. Runtime gate явно сохраняет свой предел в
6 гостевых секунд. Отдельный watchdog в 120 секунд времени
компьютера ограничивает зависший QEMU/host. Оба предела действуют до конца
тела ответа; при ошибке сокет отменяется, I/O thread завершается. HTTP retries
не добавлены, статус 400 остаётся результатом запроса для отрицательных fixtures.
QMP читает только основной поток, HTTP I/O вынесен в отдельный поток.

Причина исправления — прежний фиксированный `HTTPConnection(timeout=20)`:
в диагностическом прогоне `/finish_upload` оборвался после 20 host seconds,
когда прошло лишь 2.159237 guest seconds. Тот же неизменённый app вернул 200
на 5.307245 guest seconds; полное ожидание с диагностикой заняло 42.718 host
seconds. Worker продолжал foreground finish, media mutex был свободен.
Исходный app/ELF и код гостя не изменялись.

`qemu_http_test.py --output <new-report.json>` проверяет реальный loopback HTTP:
медленный host, превышение гостевого времени при ожидании заголовков и тела,
замершие гостевые часы, сохранение error status, ограничение размера и отказ
от внешних адресов. Эти 7 controls входят в обычный `run-all.ps1` как
`qemu_http_deadlines`, включая режим с `-SkipQemu`.

## Полнота переноса

[Callback/BSS producers](WIFI_PRODUCERS.md): 25266 CPU executions связывают
descriptor status/flag с реальным null-completion и IE → peer → PM timer.
Поле +820 идентифицировано как BSS options bit; 20 полных SDK bodies matched.
Сохранён failing-before: native period4197 переполняет microseconds, factory
period32772 превращается в нулевой интервал. В archived sdkconfig поддержка BSS
Max Idle отключена; runtime enablement/lifetime и исправление ещё открыты.

[Null completion](WIFI_NULL_COMPLETION.md): 16662 literal RV32 executions,
полные parent/quick-wake/state-setter bodies обеих SDK (519 instruction starts).
Проверены pending/retry/sleep-deadline branches, counter wrap и guarded station
reads; 9 static и 8 evidence controls проходят. Actual pointer lifetime и RF
producer/status contracts остаются открытыми, executable code не менялся.

[TIM](WIFI_TIM.md): 4808 literal RV32 executions покрывают все инструкции обоих
обработчиков (168/168 factory, 128/128 native), clock/counter boundaries и все
записи PM/counters. Native привязан к app8758BD09/ELFDA1ED0CE после Storage fix;
9 static и 6 evidence controls проходят. Transitive RF/slice/lifetime ещё открыты.

[Storage fix](NVS_STORAGE_FIX.md) исправляет верхний I/O contract и temporary
OOM leak в согласованной локальной SDK copy. Before/after fault matrix, Page
regressions, native tests и отдельные сеть/LCD gates проверены; широкий scope открыт.

[Full Storage before](NVS_STORAGE.md) квалифицирует замыкание init/read,
исполняет межсекторные сценарии и подтверждает исправление BLOB. 460 fault/retry cases
воспроизводят оставшийся верхний I/O error contract false; это следующий fix.

[NVS recovery](NVS_RECOVERY.md) исправляет унаследованные счётчики, hash/chunk
identity и скрытые I/O ошибки в локальной SDK source copy. Машинные fault/reopen
checks, новая production app и отдельные сеть/LCD gates проходят. Full Storage/
power-cut/whole-image приёмка остаётся открытой; failing-before proof сохранён.

[Partial-record repair](NVS_PARTIAL_REPAIR.md) исполняет bitmap/purge, сохраняет
частичные flash effects и проверяет652CPU executions. Остальные типы записей,
полный entry-table loader и full VM power cuts остаются открытыми.

[Factory NVS](FACTORY_NVS.md) связывает весь312-byte caller с Page::load source:
394caller +442find +2actual OOM cases, полные120/118caller instruction starts.
Source Page::load/CRC совпадает; новая entry-table purge policy требует отдельной
проверки repair/writes/faults. Весь NVS и whole-image этим не объявляются принятыми.

[Разметка runtime](RUNTIME_METADATA.md) восстанавливает десять проверенных полных
тел в отдельном read-only сеансе Ghidra. Все 453 C.JAL получили точные call edges;
20 altered-input controls проходят. Полнота образа и всех indirect calls остаётся
открытой.

[Nothrow allocation](NOTHROW_ALLOCATION.md) сохраняет real failing-before и
проверяет CPP source, compiled RV32 wrappers и NVS error propagation. Network
и exact LCD запускаются отдельно; hardware/24h/full gates этим не закрываются.

[Живое сравнение PM и отмены keep-alive](WIFI_PM_RUNTIME.md) дополняет частные
RV32-тесты: native отменяет таймер через `cnx_sta_leave` после `pm_stop` и
восстанавливает HTTP. Неуспешный factory reconnect сохранён отдельным результатом;
полный сетевой цикл и аппаратная приёмка ещё не подтверждены.

[Жизненный цикл обработчиков Wi-Fi](WIFI_EVENT_LIFETIME.md) объясняет заводской
reconnect stall: после первого GOT_IP приложение удаляет свои callbacks.
Доставка события очередью и SDK подтверждена; наша версия сохраняет обработчики
и восстанавливает HTTP. Добавлены literal RV32, metadata и runtime regression checks.

[Жизненный цикл станции и peer](WIFI_STATION_LIFETIME.md) связывает выделение,
публикацию и освобождение объектов с адресами в обоих образах. В QEMU проверены
отмена ассоциации, повторное подключение и штатный перезапуск.

[Двусторонняя карта](../reference/BIDIRECTIONAL_AUDIT.md) учитывает каждый
экспортированный factory entry и каждую прикладную C-функцию. Проверка
`correspondence_test.py` отвергает пропущенные/неизвестные цели и устаревшие входы.
Она проверяет инвентаризацию, не семантическую эквивалентность; найденные
непроверенные переходы перечислены в документе.

`http_captive.inc` проверяет неизвестные маршруты отдельно: локальный/отсутствующий
Host, порт, чужое/AP-похожее имя и STA. `captive_qemu.py` исполняет factory AP,
native AP и native STA в отдельных ВМ без LCD/debugger, с настоящими HTTP
ответами. Для `--qemu-root` нужен pinned snapshot с `frozen-inputs.json`;
остальные аргументы — `--dependency-root` и новый `--output`.
[54F4 scoped proof](../../qemu/parity/captive-portal-validation-20261020.json)
не заменяет полный suite/24h новой версии.

## Переинициализация после смены города

`city_theme.inc` проверяет четыре темы, одинаковые/новые города, отказы без
побочных эффектов, отсутствие лишних flash commits и сохранение настроек,
изменённых во время HTTP body I/O. `city_theme_qemu.py` выполняет восемь реальных
city commands и наблюдает первые init events и завершённый вывод всех тем.
`photo_reinit_qemu.py --command city` отдельно проверяет active fade с original
и native VM и точным literal factory frame. По умолчанию остаётся `--command theme`.
См. [CITY_REINIT.md](CITY_REINIT.md); это не полная или аппаратная приёмка.

## Цвета и подготовка нового JPEG

Pure color module имеет отдельные host/RV32 проверки grayscale/RGB/CMYK2–16бит
и буквальное выполнение заводских RGB helpers. C8FD прошла native regression,
отдельные cold LCD и network-without-LCD gates; новая JPEG library ещё не
подключена. См. [COLOR_CONVERSION.md](COLOR_CONVERSION.md).

Host libjpeg allocation/I/O faults и recovery после abort проверяются отдельно:
1227инъекций,36truncated recoveries и12format transitions. См.
[JPEG_FAULT_RECOVERY.md](JPEG_FAULT_RECOVERY.md). Эти результаты не заменяют
NOR/HTTP/LCD или полный/суточный прогон будущей firmware.

Actual libjpeg с одним общим NOR scratch проверен отдельной матрицей pixels,
logical faults и 2238 partial physical error recoveries. Это host execution,
не target UI integration. См. [JPEG_SHARED_SCRATCH.md](JPEG_SHARED_SCRATCH.md).
Сокращение actual NOR traffic через reversible DC/AC temporary encoding, flat
tradeoffs и независимые pixel/fault gates: [JPEG_COEFFICIENTS.md](JPEG_COEFFICIENTS.md).
Portable decoder API, resource preflight/typed refusals, RGB565 pixels, callback
faults/reuse и RV32 binding: [JPEG_DECODER.md](JPEG_DECODER.md).
Новый API с actual NOR/packed backing проверен также в standalone C2 QEMU:
[JPEG_BACKING.md](JPEG_BACKING.md). Это ещё не UI/upload/cache workflow или
доказательство общего RAM/stack/time fit приложения с Wi-Fi и дисплеем.
Persistent source/SHA/rows/journal workflow с реальным JPEG decoder, cold readonly
cache и проверкой transient source reads: [JPEG_CACHE_PIPELINE.md](JPEG_CACHE_PIPELINE.md).
Этот cache owner пока host/RV32-linked, не native UI/HTTP/ESP-IDF runtime.

Read-only [JPEG_STORAGE_LAYOUT.md](JPEG_STORAGE_LAYOUT.md) проверяет safe sectors
для scratch и пяти RGB565 caches:30unsafe cases/4controls, ни одна flash write
не выполняется. Это capacity/ownership plan, не готовый NOR backend.

Portable NOR storage core реализован отдельно: 3000random operations,83partial
fault/reopen scenarios,7actual-layout stores и6compiled mutation controls.
См. [JPEG_NOR_STORAGE.md](JPEG_NOR_STORAGE.md). Он не подключён к production.
Readonly resource/layout guard также подготовлен отдельно:27payloads + ownership
stamp, partial read/hash failures и10compiled mutants проверены. См.
[JPEG_OWNERSHIP_GUARD.md](JPEG_OWNERSHIP_GUARD.md). Atomic metadata, authorization/
SHA transport, matching assets build и codec integration ещё нужны.

Portable [JPEG_CACHE_JOURNAL.md](JPEG_CACHE_JOURNAL.md): two-bank snapshots,
durable invalidation, mandatory physical frame hash на publish/каждый hit;
33400NOR/power-cut cases,769corruptions,6boot read failures и12compiled mutants.
Independent Python wire parser проверяет реальные persisted records. Это ещё
не actual source-upload/HTTP integration, ESP-IDF/hardware или production decoder.

[JPEG_TRANSPORT.md](JPEG_TRANSPORT.md): shared revocable I/O/time budgets и
настоящий ESP-IDF flash/partition/PSA adapter.31host cases/14compiled mutants;
standalone probe исполняется в QEMU:4variants/5owned processes, real sector RMW,
fresh-process persistence, rejected legacy stamp/unknown raw flags/extra partition.
Основная app3E03/TJpgd не менялась; это storage gate без network/LCD criteria,
не готовый libjpeg codec/shared subfiles/upload integration или hardware acceptance.

## JPEG Huffman selectors

Отдельный `jpeg_selector_oracle.py` проверяет136valid/32invalid входа с
независимыми DC/AC destinations каждого компонента. HTTP upload проверяется
своим этапом `photo_qemu.py`. Это проверки формата/хранения, их результаты
не подменяют network или display readiness. См. [JPEG_SELECTORS.md](JPEG_SELECTORS.md).

## Сеть без дисплея

`network_without_display_qemu.py` запускает обе прошивки в ВМ без LCD. Свежий
SNTP и HTTP проверяются до/после reset без framebuffer/готовности дисплея.
Реальный F1/D64 прогон прошёл; boot и display/not_run отражаются отдельно.
См. [NETWORK_WITHOUT_DISPLAY.md](NETWORK_WITHOUT_DISPLAY.md).

## Холодные старты и полный кадр

Независимый `display_cold_boot_qemu.py` повторяет20cold process starts на factory
и native, сравнивая весь LCD с фактическим заводским setup frame. Boot и display
имеют свои результаты; сеть не проверяется и host HTTP forwarding отключён.
См. [DISPLAY_COLD_BOOT.md](DISPLAY_COLD_BOOT.md): происхождение эталона,
12отрицательных/положительных unit controls, запуск и аппаратные ограничения.

## Desktop/mobile настройки и холодное сохранение

`browser_controls_qemu.py` проверяет реальные страницы Clock/Advanced/Photos,
все значения тем/GIF/дат, переключатели, цвета, яркость, ночное расписание и
параметры фото на1280×900 и390×844. После reload DOM сверяется с API, затем
полный набор — с raw flash и новым процессом ВМ. Результат F1/D64:
281 UI +5 storage/source checks; сетевые и дисплейные результаты остаются
отдельными. Запуск, точный объём и ограничения — [BROWSER_CONTROLS.md](BROWSER_CONTROLS.md).

## Первоначальная настройка Wi-Fi в настоящем браузере

`browser_wifi_qemu.py` запускает `browser_wifi_flow.mjs` в установленном Chrome
с viewport390×844. Аргументы те же, что у photo gate ниже: абсолютные пути
`--qemu-root`, `--dependency-root`, `--node`, `--playwright-modules`,
`--browser-executable` и новый `--output`. Каждый сценарий имеет собственные
raw flash и профиль; доступ браузера ограничен двумя loopback адресами этой ВМ.

Проверяются реальный `/scan`, знаковый RSSI, обычный SSID и сеть с буквальным
именем `manual`, ручной ввод после пустого сканирования, Cancel/пустой prompt,
отказ при коротком пароле и успешная настройка открытой синтетической сети.
Недопустимый ввод не должен менять raw record, режим AP или число ROM boot.
При успехе JavaScript должен перейти в `about:blank`, станция получить DHCP,
синхронизировать SDK UTC через UDP и загрузить переключатели из `/getsettings`.
Затем новый процесс ВМ проверяет сохранённые credentials и режим STA.

После программного restart сравнение времени использует SDK HRT offset,
correction и systimer из matching ELF (`ntp_reply_observation`), а не сумму
RTC base и времени жизни QEMU. У каждого процесса сохраняются ROM boot count,
read-only SDK observations и UART. Исполняемый код, media banks и все flash
области вне NVS/raw settings должны остаться прежними. WPA handshake,
физический RF/captive portal, desktop UI и весь H03 этим gate не закрываются.
Это самостоятельный тест: он не добавляется задним числом в live frozen full.
Текущий F1/ELF91E2/D64 также прошёл93browser и18storage/role checks,
26inputs неизменны. Три пары процессов ВМ завершены; сырые отчёты, UART,
снимки браузера и точные исходники сохранены в
[browser-wifi-f1-validation-20261018.json](../../qemu/parity/browser-wifi-f1-validation-20261018.json).
В каждом preflight есть ровно две ожидаемые записи console об HTTP400 при
отказе короткого пароля; других console errors и JavaScript exceptions нет.
Это сетевой/browser/storage результат, не проверка изображения на LCD.

Исторический BC68/20B прошёл93browser и18storage/role checks,25inputs неизменны:
[browser-wifi-validation-20261018.json](../../qemu/parity/browser-wifi-validation-20261018.json).
В отчёте сохранены также два неуспешных запуска при разработке наблюдателя;
они не переименованы в успешные. Все шесть тестовых ВМ завершены.

## Настоящий браузер и фото в QEMU

`browser_photo_qemu.py` управляет отдельной writable ВМ и двумя холодными
процессами Chrome через `browser_photo_flow.mjs`. Передавайте абсолютные пути
`--qemu-root`, `--dependency-root`, `--node`, `--playwright-modules` (каталог
node_modules с установленным Playwright), `--browser-executable` и новый
`--output`. Используются только существующие локальные зависимости и
синтетические цветные/шумовые изображения с фиктивными EXIF/APP/COM tags.

Проверяются реальные mouse pointer events уменьшения/растягивания рамки,
ползунки и выбранные RGB pixels, JPEG240×240 без metadata, Cancel/Escape,
390×844 viewport, настоящие12multipart chunks и два cold process readback.
QMP подтверждает raw backing; HTTP-байты совпадают с photo banks. Защищённые
flash intervals и slots1–3 остаются прежними. Для каждого процесса сохраняется
отдельный UART с одним ROM boot; все inputs проверяются после выполнения.

Текущий F1/ELF91E2/D64 прошёл23browser и6storage/source checks,27inputs
неизменны. Оба процесса ВМ завершены; сырые JPEG с синтетическими metadata,
результаты Canvas, снимки desktop/mobile и UART сохранены в
[browser-photo-f1-validation-20261018.json](../../qemu/parity/browser-photo-f1-validation-20261018.json).
Исторический результат BC68/20B:
[browser-photo-validation-20261018.json](../../qemu/parity/browser-photo-validation-20261018.json).
Это отдельная browser/Canvas/storage проверка: физический touchscreen, RF,
полные LCD frames и H10 требуют своей evidence. Уже идущий frozen full suite
этот новый standalone gate задним числом не получает.

`raw_flash_observer_test.py` содержит5проверок чтения raw настроек: erased/partial
ASCII остаётся pending, точный максимальный key читается полностью, неверный key
не проходит, native dirty flag должен быть нулём до и после чтения файла. Внешний
wait_for сохраняет прежний timeout: постоянная ошибка записи продолжает падать.
Флаг взят из единственного1-byte symbol dirty в текущем ELF; его адрес и ELF hash
записаны в regional report. Factory использует прежнюю проверку точного raw key,
поскольку эквивалентный factory completion flag не доказан. Это обязательный
unit gate suite/publisher/verifier. Scoped real proof:
`../../qemu/parity/flash-persistence-observer-validation-20261018.json`.

`ap_services_qemu.py` сравнивает factory/native AP setup после6настоящих HTTP
настроек: полные RGB кадры, cache, AP/STA/time state и task set. Native snapshots
привязаны к ELF и ROM heap counters; в AP отсутствуют time_sync/weather_http.
`ap_services_contract.py` общий для suite/publisher/verifier и содержит18
отрицательных проверок evidence. Результат BC68/B44 сохранён в
`../../qemu/parity/ap-services-validation-20261018.json`; full и H10 для BC68
ещё не принимались. Platform cases setup_services/empty_station_setup_services
проверяют actual initialized AP role, включая mode1 без SSID; неизменный final
harness падает на прежних двух service modules.

Набор проверяет восстановленную прошивку и сохраняет результаты для конкретного
SHA-256 приложения и исходников. Он включает все имеющиеся функции устройства:
экраны, часы, сетевую настройку, погоду, подсветку, фотографии и веб-интерфейс.
Автоматические проверки дополнены приёмочными сценариями для платы и браузера.
Успех автоматического набора не означает, что эти приёмочные сценарии выполнены,
и не доказывает полное совпадение всех путей с заводской прошивкой.

## Запуск

Из корня репозитория в PowerShell 7.5 или новее:

```powershell
& .\Small_TV\src\tests\run-all.ps1
```

По умолчанию запускаются C-тесты на компьютере, проверка артефактов, выполнение
машинного кода обеих прошивок и полный запуск обеих прошивок в QEMU. Нужны MSVC
с поддержкой C11 atomics, локальный Python ESP-IDF, Node.js 18+ для JavaScript,
уже собранные BIN/ELF и
профиль Small TV в `C:\Work\QEMU-ESP32`. Пути можно передать через `-VsDevCmd`,
`-PythonPath` и `-QemuRoot`. Если производственные исходники изменились, сначала
выполните `Small_TV/src/build.ps1`: проверка целостности отклонит старую сборку.
При первом запуске машинных тестов зависимости устанавливаются явно:

```powershell
& .\Small_TV\src\tests\run-all.ps1 -InstallOracleDependencies
```

Для быстрого запуска без эмуляторов:

```powershell
& .\Small_TV\src\tests\run-all.ps1 -SkipMachine -SkipQemu
```

Обычная сборка прошивки работает с `DEBUG=OFF`; сообщения INFO не служат
условием успешной загрузки. QEMU helper читает настоящие флаги Wi-Fi/SNTP и
адрес DHCP из RAM, определяя их по ELF, чей SHA-256 записан в заголовке `app.bin`.
Отдельный модуль `esp_elf.py` разбирает ELF32; 12 проверок контролируют границы,
типы объектов, соответствие ELF/BIN и чтение состояния без записи в память.
Их исходники и helper входят в зафиксированные входы общего набора.

Время проверяется по точной метке сформированного NTP-ответа, доступной через
read-only QOM `last-ntp-reply` в обоих режимах отладки QEMU. Проверка учитывает
реальные `s_microseconds_offset`, `s_correction_us` и UNIT0 systimer: после
reset SDK использует собственное начало отсчёта. Сравнение только RTC boot-time
с временем жизни QEMU неверно, как и сравнение с поздним временем хоста при
`icount`. Предел ошибки остаётся меньше секунды до и после reset; после reset
требуется новый NTP-ответ. Publisher и verifier независимо пересчитывают результат
из сохранённых чисел и отклоняют неполные либо подменённые данные.

Расширенные transport-сценарии пока читают диагностические события DNS/NTP;
для полного набора нужен QEMU, собранный с `-DebugLogging`. Это независимо от
`DEBUG` прошивки. Проверки обычной сборки QEMU выполняются отдельно с теми же
UDP-пакетами, часами, HTTP и LCD.

`wifi_scan_test.mjs` исполняет реальные обработчики списков Wi-Fi из двух
сгенерированных страниц. Восемь случаев проверяют отрицательный и нулевой RSSI,
отсутствующее/нечисловое измерение, буквальный SSID с HTML-символами, значение
выбранной сети и первый выбранный пункт setup. HTTP/DOM здесь заданы фикстурами;
не относящиеся к сканированию GET настроек удерживаются без ответа. Старый optional
список settings проверяется с его DOM-контролом; на нынешней settings-странице
пользователь переходит к сканированию через отдельную страницу Wi-Fi Setup.

Такой отчёт помечается как `reduced`, а пропущенные группы — `not_run`.
При ошибке любой включённой группы скрипт возвращает ошибку. Полный JSON и логи
сохраняются в `.build/small-tv-functional/<время>/`; `-OutputDirectory` позволяет
выбрать каталог. Свежие результаты записываются заново, старые отчёты не служат
основанием для успешной проверки. Копия проверенных результатов находится в
[functional-validation.json](functional-validation.json).

Публикация компактной копии после полного запуска:

```powershell
& .\.idf\tools-v6.1\python_env\idf6.1_py3.12_env\Scripts\python.exe `
    .\Small_TV\src\tests\publish-report.py <каталог-запуска>\report.json
```

Публикация отклоняет неполный/неуспешный запуск, изменённые тесты и несовпадающие
образы приложения между группами. Логи ВМ и содержимое пользовательских настроек
в публикуемый отчёт не включаются.

После публикации `src/tools/verify_artifacts.py` обновляет `src/validation.json`
из этого полного отчёта и текущей сохранённой сборки. Он повторно проверяет
исходники/ресурсы, отклоняет старый образ или изменённые тесты, вычисляет размер
приложения и свободное место по таблице разделов, а расход DIRAM берёт из карты
линковщика через `esp_idf_size`. Количество функций и меток исправлений также
вычисляется из C-кода. Запуск из корня репозитория:

```powershell
& .\.idf\tools-v6.1\python_env\idf6.1_py3.12_env\Scripts\python.exe `
    .\Small_TV\src\tools\verify_artifacts.py
```

Расход DIRAM — статические данные линковщика; измерение свободной памяти на
работающей плате остаётся отдельной проверкой.

Скрипты не прошивают плату, не выполняют OTA и не меняют исходный дамп.
QEMU работает без SDL, с отдельными копиями флеша и синтетическими настройками;
созданные им виртуальные машины закрываются после тестов.

Пять photo gates (`photo_frames`, `photo_brightness`, `photo_controls`,
`photo_reinit`, `photo_settings`) создают новые собственные raw-копии флеша с `persistent=True`.
Это разрешает запись только в тестовую копию, а не повторное использование
пользовательского flash. Перед наблюдением `query-block` подтверждает прямой
raw backend: в режиме `-snapshot` guest writes оставались бы в скрытом overlay,
и сравнение базового файла не проверяло бы целостность гостевого носителя.
После остановки ВМ сравниваются защищённые диапазоны с первоначальными SHA.
Отсутствующая или отрицательная `direct_flash_backing` отклоняется publisher
и verifier; старые snapshot-backed reports не получают этот признак задним числом.

`weather_qemu.py` проверяет настоящий DNS/TCP/HTTP обеих прошивок через локальный
сервер заданных ответов: ошибку 503, повторный запрос, Kelvin/отрицательные значения,
влажность и ветер, смену данных через `/updateCity`. Значения читаются из живой RAM
без изменения программы; ABI нашей структуры берётся из DWARF текущего ELF.
После окончания заставки по виртуальному времени сравниваются непустые участки
LCD с температурой, влажностью, подписью и иконкой. Заводская обработка JSON при
HTTP 503 записана как ошибка; наша прошивка отклоняет его и сохраняет предыдущий
успешный кеш. Это проверка сетевого стека с синтетической погодой, а доступность
реального сервиса OpenWeatherMap остаётся отдельной ручной проверкой.

## Что проверяется автоматически

`photo_frames_qemu.py` проверяет полный JPEG/IP-footer/fade pipeline обеих
прошивок: базовые84 actual completed frames и девять одинаково заданных сцен с настоящими
декодерами. Сохраняется отличие исправленного восстановления яркости после fade.
Начальные phase0/1 до первого полного изображения относятся к разным startup
политикам; все шесть фаз проверяются на следующих переходах. Подробности —
[photo-frames-checks.md](../../qemu/parity/photo-frames-checks.md).

В ночном native-профиле NTP-сервис не отвечает до конца первых двух переходов.
Наблюдение сохраняет ранние кадры и добавляет полные шестикадровые циклы до
настоящей синхронизированной night restore, максимум шесть циклов всего. Во всех
кадрах остаются обязательными пиксели/PWM/continuity и циклический порядок фото.
Текущий [scoped прогон](../../qemu/parity/photo-night-observation-validation-20261017.json)
проверил102кадра,9normalized scenes и14negative evidence controls; это не full/H10.

`photo_brightness_qemu.py` посылает настоящий brightness form в idle между
фотографиями, проверяет новый PWM, все pixels/footer и отсутствие новой fade.
Factory и исправленный C должны применить изменение за ограниченное время,
не ожидая interval60. C-case `clock_photo_idle_brightness` проверяет также
day/night/calendar изменения и отсутствие лишних SPI/LEDC операций.
См. [photo-idle-brightness-checks.md](../../qemu/parity/photo-idle-brightness-checks.md).

`photo_controls_qemu.py` трижды отправляет `/setclocktype` с прежним номером
фототемы. Каждый запрос запускает следующий fade за ограниченное время,
сохраняя photo round-robin; проверяются весь кадр, LEDC и transient command
revision. Host tests дополнительно исключают лишние NVS commits, platform case
проверяет объединение команд до прохода UI. Общий `photo_controls_contract.py`
используется publisher/verifier для brightness и theme command evidence.
См. [photo-reselect-checks.md](../../qemu/parity/photo-reselect-checks.md).

`photo_reinit_qemu.py` повторно выбирает фототему во время незавершённого
перехода. Точка останова в реальном HTTP handler подтверждает активную фазу;
проверяется следующий полный кадр. Заводской чёрный экран сохраняется в отчёте
как установленная ошибка, исправленный C должен начать переход заново, сохранив
очередь фотографий. См. [photo-reinit-checks.md](../../qemu/parity/photo-reinit-checks.md).

`photo_settings_qemu.py` меняет маску и интервал настоящими HTTP-запросами
во время активного fade. Шесть сценариев на обеих прошивках проверяют отключение
текущего/следующего слота, пустую маску, включение слота и интервалы 60 → 3 / 5 → 9.
Для каждого сравниваются текущий и следующий полные кадры, фаза, PWM и время
следующего события по наблюдаемым ISR counters. При сокращении периода счётчик
может превышать новое значение: ближайшая секундная граница выполняет `>=`
и сбрасывает его естественным образом. Проверки `photo_settings_contract.py`
обязательны в suite/publisher/verifier; сохранённые исходники и флеш неизменны.
Подробности — [photo-settings-checks.md](../../qemu/parity/photo-settings-checks.md).

`report_aggregation` проверяет реальный общий JSON reader и serializer: даты
сохраняются строками с исходным country offset, включая midnight, DST overlap и
дробный offset. PowerShell `ConvertFrom-Json -DateKind String` предотвращает
неявное преобразование независимой календарной reference в host timezone.

`advanced_qemu.py` проверяет сохранённый NTP в настоящем chunked HTML: обычное
имя, спецсимволы, 64 кавычки и пустое значение; ключ не попадает в страницу.
Гость работает на собственной raw-копии, прямой backend подтверждён `query-block`.
Gate `advanced_http` обязателен в QEMU suite/publisher/verifier.
См. [advanced-editor-checks.md](../../qemu/parity/advanced-editor-checks.md).

Обязательный gate `photo_qemu.py` проводит настоящий multipart upload,
download и cold boot через SDK/flash. Valid/invalid JPEG, занятая сессия,
порядок и retries проверяются без подмены application server. Четыре процесса
проверяют cold boot сразу после finish и start незавершённой замены без debounce
паузы. Power cut посреди flash write не моделируется; подробности —
[photo-http-checks.md](../../qemu/parity/photo-http-checks.md).

`machine_jpeg_inputs` дополняет public assets восемью synthetic JPEG variations
и двенадцатью header/entropy/restart errors. Сравниваются все пиксели с actual
factory decoder, отсутствие рисования при discard validation и native cleanup.
Pillow нужен только для воспроизведения закреплённых файлов. Описание:
[jpeg-header-checks.md](../../qemu/parity/jpeg-header-checks.md).
Эта же группа проверяет ещё 4 корректных 1/16-bit Huffman boundaries и 17
невозможных таблиц с рабочим entropy: DC depth 1 и AC depths 1…16. Ошибки
должны отклоняться до начала декомпрессии; буквальный factory acceptance
записывается отдельно. [Huffman-проверки](../../qemu/parity/huffman-checks.md).

`jpeg_dht_oracle.py` добавляет128случаев: четыре valid controls и124invalid
unused branches (reserved AC symbols, DC boundaries и all-one words на разных
глубинах). Malformed DHT должен отклоняться до entropy даже при корректном DC0/EOB.
Полный panel guard и discard validation проверяются независимо. Этот child gate
обязателен внутри `machine_jpeg_inputs`; общий `jpeg_dht_contract.py` проверяет
доказательства в runner/publisher/verifier, включая семь rejection controls.
`photo_qemu.py` дополнительно требует400/absent для трёх reserved-table JPEG
через настоящую загрузку. [Спецификация, before/after и область проверки](../../qemu/parity/jpeg-dht-checks-20261018.md).

Группа `machine_timezones` исполняет настоящий код преобразования времени и libc:
36,404 сравнения для 109 исходных ключей стран, все записанные переходы ±1 секунду,
будущие правила до выборок 2400 года, неизвестная страна и ошибки epoch/указателя.
Независимая модель — Python ZoneInfo с закреплёнными TZif IANA. Сценарии
`time_zone_boundaries`, `clock_timezone_classic` и `clock_timezone_simple`
проверяют реальные рабочие циклы при DST, смене страны и обратном скачке времени.
Транспорт повторов SNTP и признак успешной синхронизации этим не проверяются.
Подробности: [timezone-checks.md](../../qemu/parity/timezone-checks.md).

Группа `timezone_sources` проверяет офлайн-загрузчик закреплённых данных:
повреждение архива, разные версии IANA/package, отсутствующие и дублированные
файлы, неподдерживаемые будущие DST-правила и сохранность прежних данных при
отказе. Контрольный архив не устанавливается и его Python-код не выполняется.
При наличии настоящего wheel `timezone_update_test.py --wheel ... --output ...`
также сверяет все TZif и сгенерированный C header с текущим snapshot. Обновление
из открытых источников описано в [resources/timezones/README.md](../resources/timezones/README.md).
Обычная сборка и этот тест не требуют доступа к сети.
Отдельный результат настоящей загрузки и воспроизведения snapshot сохранён в
[timezone-update-validation.json](timezone-update-validation.json); он не заменяет
полную runtime-проверку прошивки.

Группа `machine_time_state` исполняет настоящий RV32-код notification/validity,
заводского calendar cache и restart counter. `qemu.time_http` дополнительно
проверяет реальные UDP NTP-пакеты, отказ серверов 1/2, настройку сервера 2,
2024/2026/backward/post-2038, отсутствие sync после reset и восстановление.
Системное время сверяется по настоящим RTC/HRT компонентам SDK, все пиксели
полосы даты — по независимым bitmap. Буквальные заводские ошибки сохранены
отдельно от ожидаемого исправленного поведения. Подробнее:
[time-sync-checks.md](../../qemu/parity/time-sync-checks.md).

`qemu.regional_http` проверяет исходный 20-байтный country slot, все 15
региональных ключей через реальные HTTP/SNTP, независимые IANA календари,
пиксели даты и холодный старт обеих прошивок. Host C дополнительно проводит
все 109 ключей через API/import/export/persistence и проверяет миграцию
344-байтного NVS v1 в 364-байтный v2. Рабочие задачи проверяются при смене
только региона, включая максимальную длину. Буквальная заводская задержка
перерисовки сохранена отдельно; для проверки оригинальных региональных пикселей
используется штатная смена темы, для нашей прошивки — прямое обновление.
Подробнее: [regional-settings-checks.md](../../qemu/parity/regional-settings-checks.md).

Новый обязательный `qemu.calendar_http` проверяет 14 natural calendar/DST
boundaries в classic/simple/dial обеих прошивок: 84 перехода и 168 полных кадров.
IANA календарь и factory instructions используются как разные эталоны; между
before/after не допускается новая синхронизация. Все шесть date/hour styles
чередуются по случаям в каждой теме. Полный результат этой новой матрицы пока
не опубликован. Подробнее: [calendar-transport-checks.md](../../qemu/parity/calendar-transport-checks.md).

`qemu.completed_scenes` сравнивает все пиксели завершённых classic, weather и dial
кадров с реальными инструкциями того же ELF/оригинала. Аппаратные точки наблюдения
не изменяют гостевой код/RAM/PC. Проверяются 24 кадра, включая чистый полный
эталон после 40 guest seconds, реальный HTTP и JPEG/BMP. Ещё 40 полных сцен
сопоставляют одинаковые входы и объявленные factory corrections. Яркость выводится
из настоящих LEDC/GPIO регистров; первый digital frame должен использовать
настроенную яркость. Подробнее: [completed-scene-checks.md](../../qemu/parity/completed-scene-checks.md).

Группа `machine_text` исполняет RV32 декодирование UTF-8, копирование полного
префикса, измерение и отрисовку: все ASCII и 452 non-ASCII глифа в трёх размерах,
границы полей, прозрачный вывод, ошибочные последовательности и защитные байты.
Независимая модель читает исходные BDF/factory bitmap, не generated C header.
`qemu.text_http` проверяет настоящий UTF-8 POST, фрагментированный ответ погоды,
15-byte границу, пиксели, защитные полосы и полный цикл Unicode-прокрутки.
Заводской сбой UTF-8 city/NULL HTTP-client проверяется в отдельной ВМ; штатные
сеансы обеих прошивок должны завершаться без panic. Подробности:
[text-checks.md](../../qemu/parity/text-checks.md).

Группа `qemu_profile` проверяет repo-owned `Small_TV/qemu/profiles/small-tv-c2.json`
через shared QEMU compiler: реальные GPIO из `board.h`, unchanged hardware-only /
offline defaults, NTP/SSID, generic ServicePort и URL overrides/metadata privacy.
Full QEMU tests и comparator используют тот же профиль; publisher сверяет точные
profile/launcher/comparison/compiler hashes. Нужен QEMU с новыми generic service
properties (`f4322a8a8f`); изменение checkout без пересборки бинарника недостаточно.
Тесты погоды/полей используют `service_port`, сохраняя оригинальный HTTP protocol.

При параллельной работе над QEMU можно передать `-HttpHelperOverlay <каталог>`
с точной копией закоммиченного `small_tv_http_test.py` и `manifest.json`, содержащим
его SHA-256 и source commit. Только UTF-8 fixture использует эту копию; остальные
helper modules и эмулятор берутся из `-QemuRoot`. Отчёт сохраняет фактическое
происхождение и отклоняет изменение QEMU/profile/helper во время полного запуска.
Обычный запуск использует текущий helper без overlay; для него нужен аргумент
`ensure_ascii` в HTTP-клиенте. Overlay не меняет файл или ветку репозитория QEMU.

Группа `machine_jpeg` исполняет оба настоящих JPEG-декодера для всех 107 изображений
и сравнивает 6,163,200 RGB565 пикселей с фоном. Дополнительно проверяет 35 сценариев
ошибок/повтора/валидации и семь вариантов размещения/кадрирования. Подготовка и
декомпрессия различаются наблюдением реального входа в `jd_decomp`; ошибки до
отрисовки сохраняют кадр, ошибки MCU очищают известную область. Имена/смещения
анимаций берутся из архивного контейнера. Метрики не являются процентом покрытия.
Подробности — [jpeg-checks.md](../../qemu/parity/jpeg-checks.md).

Группа `machine_classic` сравнивает 261 набор полей классической темы и идентичность
выбранных изображений, 1 545 переходов курсора GIF и три проверки недопустимого
числа кадров. JPEG/BMP-вызовы фиксируются как граница, а декодирование проверяется
отдельно. Заводская ошибка отбрасывания символа у края панели сохраняется в отчёте
как намеренное отличие; четыре проверки требуют точные видимые биты оригинального
символа. Объём проверки описан в [classic-checks.md](../../qemu/parity/classic-checks.md).
Сценарий `clock_animation_selection` исполняет основной цикл нашей прошивки:
проверяет выбор более короткого GIF и сохранение кадра при возврате из простой темы.

Новая группа `machine_weather` выполняет оба настоящих BMP-декодера для 18 иконок,
сравнивает последовательные смены длинных/коротких/пустых полей и отсутствие погоды,
191 кадр прокрутки и ошибки чтения заголовка/строк с успешным повтором. Исправления
очистки и границ сравниваются с отдельно объявленной исправленной заводской моделью;
буквальные отличия сохранены. Прокрутка — запрошенное расширение. Сценарии
`text_field_windows`, `weather_field_cleanup`, `clock_text_scroll` проверяют края,
паузы/развороты, неподвижность коротких строк, загрузочную блокировку и смену темы.
Подробности: [weather-checks.md](../../qemu/parity/weather-checks.md).

Группа `machine_calendar` проверяет 96 полных кадров обеих тем при скачках
года/календаря с теми же часами, минутами, секундами и номером дня года, повторе
одинакового состояния и замене длинной даты короткой. Два сценария
`clock_calendar_classic`/`clock_calendar_simple` также выполняют настоящий
основной цикл после скачка epoch без минутного флага. Описание и отрицательное
свидетельство: [calendar-checks.md](../../qemu/parity/calendar-checks.md).

В полном QEMU-наборе `field_qemu.py` проверяет реальные HTTP-смены города,
длинные и короткие поля, обе стороны/паузы прокрутки, задержанный ответ сервиса,
сохранение фазы после применения нового поколения погоды, возврат в тему,
недоступную погоду, повтор и неизвестную иконку. Пиксели города/названия/иконки
сравниваются с независимыми исходными bitmap и соседними полосами границ.
Пока внешний HTTP-ответ удерживается сервером, длинное поле обязано продолжать
двигаться. После публикации тех же данных фаза сохраняется; прежнее требование
замораживать UI удалено вместе с ненужным программным ожиданием.

Группа `frontend` также исполняет 11 сценариев реального скрипта загрузки фото
с управляемыми HTTP ACK: один/несколько/25 блоков, точные multipart-байты, запрет
следующего блока до ACK, повторы HTTP/network errors, лимит попыток и ошибки
start/finish/download. Успешные блоки не добавляют программных пауз; backoff
сохраняется только между повторными попытками. Встроенный upload-модуль обязан
совпадать с исходником, а MJS-тест включён в полный список test inputs. См.
[photo-upload-waits-checks.md](../../qemu/parity/photo-upload-waits-checks.md).

Обязательный `qemu.body_http` выполняет реальный HTTP с двумя клиентами: обычные
JSON-фрагменты, оборванное тело, медленная передача отдельных байтов и завышенный
Content-Length. Второй GET должен отвечать в прежней границе 6 guest seconds,
неполный POST — HTTP 400. Общий срок чтения тела — 5 секунд; прогресс его не
сбрасывает, cleanup SDK не должен повторно ждать оставшееся тело. Publisher и
verifier проверяют все четыре случая, 15 отрицательных consumer controls и
точные input identities. Это часть H09, а не полная конкурентная/24h приёмка.
См. [http-body-deadline-checks-20261017.md](../../qemu/parity/http-body-deadline-checks-20261017.md).

`qemu.concurrency_http` обязательно проверяет два одновременно стартующих
HTTP-клиента: конкурирующие upload sessions, одинаковые/конфликтующие повторы,
scan и GET, независимые настройки и одновременный restart во время частичной
загрузки. Реальные weather/renderer cache, warm/cold boot, все JPEG bytes и
защищённые области raw flash проверяются без guest state writes. Требуются
34 условия, 16 пар и 20 consumer rejection controls; ограничение каждой пары
остаётся 6 guest seconds. Это заданный H09-сценарий, не исчерпывающий перебор
interleavings или аппаратная/24h приёмка. Подробности:
[concurrency-checks-20261017.md](../../qemu/parity/concurrency-checks-20261017.md).

Группа `frontend` компилирует JavaScript трёх страниц и проверяет удаление
APP/COM без изменения JPEG scan, ошибочные заголовки и 156 вариантов геометрии
кадрирования (края, масштаб, портрет/альбом и недопустимые параметры), а также
23 проверки изменения размера за все четыре угла, неподвижного противоположного
угла и границ изображения. Публикация
проверяет хеши страниц и модулей, чтобы не использовать результат старого UI.
Реальные Canvas, выбор области, отмена и загрузка в QEMU проверяются отдельно
через браузер; это не означает прохождение всех аппаратных сценариев H01–H09.
Последняя такая проверка сохранена в [browser-regression.json](../../qemu/browser-regression.json):
изменение размера рамки мышью, загрузка выбранной области из PNG 960×640,
JPEG 240×240 без APP/COM, отмена с неизменным хешем слота, пять превью после
перезагрузки и чтение настроек из реального HTTP виртуальной прошивки.

| Функция | Проверки и ожидаемый результат | Исполняемый тест |
|---|---|---|
| Настройки и сохранение | Заводской сектор имеет приоритет над NVS; миграция старого NVS; границы полей; сохранение/повторное чтение; ошибка записи допускает повторную попытку | `native_test.c`, `test_factory_settings`, `test_http_transport` |
| Веб-API | Все 34 заводских пары метод/URI и 6 дополнительных страниц дают успешный ответ; ошибочный запрос к каждому POST, кроме принимающего произвольное тело `/restart`, отклоняется | `http_contracts.inc`, `artifact_test.py` |
| HTML-страницы | Реальные встроенные байты setup/settings/photo; все алиасы; выбор `/` в AP/STA; advanced; captive redirect | `test_http_pages` |
| Четыре темы | Выбор 0…3, переключение в основном цикле; начальная и частичная перерисовка; простые и аналоговые часы сравнены по всем 57 600 пикселям | `test_http_ranges`, `ui_transitions`, `clock_coordinator`, `machine_oracle.py` |
| Заставка и настройка | Стартовая полоса, её ограничение и 181 шаг; затем рабочий экран; отдельный режим настройки AP | `ui_transitions`, `clock_coordinator`, `wifi_setup`, QEMU |
| Время и формат | 12/24 часа, три порядка даты, дни недели, переход минуты/часа, независимые события секунд/минут, исправление воскресенья | `test_http_ranges`, `machine_oracle.py`, `control_oracle.py` |
| Таймеры и события | 79 296 шагов заводского/нашего машинного кода; накопление и выборочное потребление флагов; реальный основной цикл; ISR не выполняет SPI | `control_oracle.py`, `clock_coordinator` |
| NTP и часовой пояс | Настройка TZ без сети; GB/HU и неизвестная страна; три сервера и резервный сервер; изменение настроек; ошибка и повторный запуск; реальный SNTP в QEMU | `time_worker`, QEMU boot/reset |
| Wi-Fi | Открытая сеть и WPA2; событие выдачи IP; четыре повторных подключения и сброс счётчика; переход в setup после отказа SDK, без преждевременного сброса во время DHCP; сохранённый SSID при mode=2 не включает STA | `wifi_setup`, `wifi_open_station`, `wifi_reconnect_scan`, `wifi_failed_retries`, `wifi_pending_dhcp`, `wifi_failure_recovered`, `wifi_fallback_qemu.py` |
| Сканирование Wi-Fi | Получение SSID/RSSI; пустой результат `[]`; ошибка со статусом 503; событие отключения при сканировании не расходует попытку; подключение возобновляется после сканирования; реальный scan в APSTA | `wifi_reconnect_scan`, `test_http_pages`, QEMU HTTP |
| DHCP и captive DNS | Адрес 192.168.43.1, маска и DNS offer; A-ответ; AAAA без IPv4-ответа; усечённые, слишком длинные и сжатые вопросы; границы буфера | `wifi_setup`, `test_dns` |
| Погода | Успешный HTTP с разбитым телом; Kelvin, отрицательная температура, влажность, ветер и направление; код HTTP≠200, ошибка передачи/разбора, переполнение 8192 байт; URL encoding; смена города во время запроса; очередь нового запроса; отключение ключа и сети | `test_weather`, `weather_worker` |
| Поля классической темы | Перерисовка после изменения формата/единиц/минуты; десять шагов подписи; постоянный курсор анимации и переход через конец; значения погоды и режим без неё | `ui_transitions`, `clock_animation_selection`, `classic_oracle.py` (пиксели полей и идентичность media-вызовов) |
| Подсветка | GPIO18, LEDC 1 кГц/13 бит; фактическая последовательность timer/channel/set/update; duty 0…8191; все 1440 минут × 6 часов начала × 8 часов конца; пропуск неизменившегося duty, повтор принудительного setter, восстановление после fade и ошибки timer/channel | `backlight_schedule`, `backlight_oracle.py` через `control_oracle.py` |
| Дисплей и графика | GPIO1/4/5/6, SPI2 mode 3/40 МГц, reset и команды ST7789, RGB565 big-endian, включённые конечные координаты 239; clipping/stride; LSB-first и прозрачные bitmap; линии | `display_protocol_clipping`, `machine_oracle.py` |
| Шрифты | Исходные таблицы проверяются по хешам; glyphs 16/24/32/40/64/80; недопустимая высота; геометрия толстых стрелок | `prepare_resources.py`, `artifact_test.py`, `ui_transitions`, `machine_oracle.py` |
| Ресурсы | Декодируются 107 JPEG, 98 кадров пяти анимаций и 18 погодных BMP; размеры/границы чтения/неверный кадр; оба машинных JPEG/BMP-декодера, ошибки, повторы и размещение | `test_assets`, `jpeg_oracle.py`, `weather_render_oracle.py` |
| Слайд-шоу | 13 440 переходов: все 32 маски, 6 стадий fade, 5 позиций; блокировка, изменение маски, новый флаг во время fade; восстановление выбранной яркости | `control_oracle.py`, `clock_coordinator` |
| Загрузка фото | Полный HTTP start/chunk/finish/get; байты совпадают; пять переключателей; 4096-byte chunks, порядок и повтор; несовпадающий повтор, неполная загрузка и тайм-аут 120 секунд | `test_http_photo_cycle`, `test_uploads`, `test_multipart` |
| Валидация фото | Baseline 240×240; неверный размер, EXIF и данные после JPEG не публикуются; незавершённый слот отсутствует | `test_uploads` |
| Некорректный HTTP | Числа/строки/дроби/переполнение, неверные типы и пустые поля; запрос более 4096 байт; частичное чтение; два тайм-аута допустимы, третий/разрыв — ошибка; чужой Origin отклоняется; состояние не меняется | `test_http_ranges`, `test_http_transport` |
| Перезапуск | Запросы объединяются; пауза 800 мс; ошибка сохранения запрещает restart; повтор после исправления разрешён | `restart_persistence_failure`, QEMU |
| Ошибки инициализации | Недостаток памяти/ошибка создания task; каждый из пяти этапов GPTimer возвращает ошибку, последующие вызовы не выполняются | `wifi_allocation_failure`, `wifi_task_failure`, `timer_driver_failures` |
| Сборка и 4 МиБ flash | Хеши BIN/ресурсов/исходников; XOR/SHA-256 образов; MD5 таблицы разделов; размер приложения; отсутствие перекрытия и OTA-разделов; заводской дамп не изменён | `artifact_test.py` |
| Полная прошивка | Загрузка из ROM/bootloader, завершение app_main, работа дисплея, отсутствие panic/watchdog; DHCP и изменение времени через SNTP; повторная загрузка после reset; все пять сцен обеих прошивок | `qemu_suite.py` |
| Первоначальная настройка по сети | Настоящие HTTP/TCP через localhost: setup → scan → configure → сохранение → reboot → STA → NTP; повторный запуск и reset; две ВМ с отдельными портами и независимыми настройками | QEMU `small_tv_http_test.py` |

Для ручного открытия ВМ используйте команду и карту портов в
[описании QEMU](../../qemu/README.md). Режим `setup` выделяет соседние отдельные
порты AP/STA; `clock` — порт станции. Автоматический выбор начинается с 18080.
В заводском сценарии SSID вводится вручную: подтверждённая ошибка `/scan` при
нуле результатов отмечена как исключённая проверка. В нашем сценарии успешный
scan обязателен, а возврат `[]` без падения проверяет производственный HTTP-код.
Заводскому `/configure` отправляется компактный JSON его браузера; наш обработчик
дополнительно проверяется на обычных JSON-запросах с пробелами.

C-тесты исполняют производственные `.c`, а не копии их алгоритмов. В первом
наборе платформенные операции используют flash/NVS в памяти и модель HTTP I/O.
В `platform_test.c` адаптированы только ESP-IDF API, время и точки блокировки
задач; задания, обработчики событий, код HTTP-клиента, LCD и основной цикл часов
исполняются из производственных исходников. Тестовый дисплей декодирует реальные
SPI-байты в RGB565. При тестировании классической темы media-вызовы фиксируются
отдельно: настоящий JPEG/BMP decoder проверяется в первом наборе.

Детерминированная подача событий не проверяет гонки настоящего FreeRTOS.
Отдельный `startup_qemu.py` измеряет первый actual classic frame после настоящего
UDP SNTP notification через read-only аппаратные GDB breakpoints. Критерий —
не более 0,5 guest s после callback; отсутствие SNTP/IP и photo theme покрыты
платформенными сценариями. Он включён в обязательный QEMU suite; отдельный запуск:

```powershell
python Small_TV/src/tests/startup_qemu.py --dependency-root C:/Work/yoRadio `
  --qemu-root C:/Work/QEMU-ESP32/.worktree/small-tv-wifi-link `
  --output .build/startup-check
```

Число `checks` включает обходы диапазонов и пикселей и не является процентом
покрытия кода. Никакой результат успешного host HTTP не выдаётся за успешный
запрос погоды из QEMU или физической платы. Сравнение QEMU-снимков измеряет
разницу; процент совпадения не служит критерием успеха. Машинные тесты сохраняют
отличия от неизменённого оригинала и отдельно проверяют исправления известных
ошибок (воскресенье, геометрия стрелок, устаревающая минута).

## Приёмочные сценарии для платы и браузера

`wifi_fallback_qemu.py` сравнивает обе прошивки с настоящими Wi-Fi/SDK/SLIRP:
штатный `filter-buffer` задерживает внешние Ethernet-ответы до30guest seconds,
сохраняя радиоассоциацию. До release должен сохраниться mode1 без reset, затем
реальный DHCP и station HTTP должны заработать. Отдельно внешняя точка доступа
выключается через `station-ap-online`: исчерпание SDK retries сохраняет mode2,
один раз перезагружает плату и открывает setup. Восстановление внешнего AP не
должно включить STA при сохранённом mode2. Гость не получает подставленных
событий/регистров/RAM; code/media остаются прежними. Общий contract23negative
controls используется suite/publisher/verifier. Это проверка QEMU, не физического RF.

`netif_roles_qemu.py` входит в `qemu_suite.py` и проверяет реальные списки
ESP-NETIF: ровно `WIFI_STA_DEF` в станции и `WIFI_AP_DEF` в setup, в том числе
после HTTP `/scan`. Сначала заводской SDK создаёт синтетические credentials
`yoRadio-QEMU` при настоящем подключении. Его NVS используется в обеих setup
фикстурах; остальные байты станции сохраняются, затем меняется только raw mode.
В native драйвере используется RAM storage, поэтому собственные дубли SSID в
SDK NVS не требуются. Парсер ESP-IDF5.5.4 из `--dependency-root/.idf/v5.5.4`
подтверждает namespace/SSID/AP-info и CRC; пользовательский NVS не используется.

Заводские адреса связаны с SHA полного dump и assembly в
`src/reference/assembly/netif-20261018`; native символы/смещения берутся из
DWARF ELF, связанного с `app.bin`. `netif_observer.py` ограничивает чтение
RAM/DROM, обнаруживает циклы, плохие указатели/ключи и лишние интерфейсы.
Семь offline tests и17 evidence rejection controls обязательны в suite/publisher.
Самостоятельный запуск из репозитория с нужным SDK/ELF:

```powershell
python -X utf8 Small_TV/src/tests/netif_roles_qemu.py `
  --qemu-root C:/Work/QEMU-ESP32 --dependency-root C:/Work/yoRadio `
  --output .build/netif-roles-new
```

Проверено на B44: четыре реальных потока прошли; прежний app6324 тем же
наблюдателем отвергнут за AP+STA в станции. Это ограниченная role/scan проверка,
не полная приёмка и не длительный memory trend.

В интегрированном [исправлении offline clock](../../qemu/parity/offline-clock-checks.md)
устранены остановка активной темы и подмена IP при потере Wi-Fi.
`clock_offline_dst_*` и `clock_offline_photo` проходят с production C и SDK
адаптерами; `network_oracle.py` сравнивает реальные RV32 event/cache instructions
и bounded original dispatch. `machine_network` включён в обязательный общий
набор; естественная потеря сети также проверяется в отдельном QEMU workload.

По уточнению о программных задержках удалён guard, который приостанавливал UI
до завершения асинхронного HTTP погоды. Сценарии `clock_weather_pending_*`
проверяют активные часы во время запроса. Обязательный `weather_wait_qemu.py` удерживает
реальный внешний ответ и проверяет смену минуты при RUNNING=1; старый app
воспроизводит ожидание тайм-аута. См.
[software-weather-wait-checks.md](../../qemu/parity/software-weather-wait-checks.md).
Этот test включён в `qemu_suite.py`; `field_qemu.py` проверяет прокрутку при
удерживаемом ответе, а publisher требует `responsive_refresh_phase`.

Полная приёмка по таблице ниже пока **не выполнена**. Часть H03/H04 проверена
на исторической DAF:31 браузерный случай и21 storage/identity checks; ночной режим,
desktop/mobile crop/upload/cancel, настройки и cold boot. Подробный объём и
ограничения: [browser-controls-20261017.md](../../qemu/browser-controls-20261017.md).
Эта проверка не закрывает H03/setup целиком, H09/H10 или физическую плату.
На текущей `8304f1a4` отдельный [восьмисценарный браузерный прогон](../../qemu/parity/uri-browser-controls-validation-20261017.json)
подтвердил setup→STA, query pages, настройки часов/ночного режима, пять превью,
интервалы3/60, маски17/0 и cold persistence. API и raw settings до/после совпали;
upload/crop/mobile этим прогоном не перепроверялись. Полный прогон кандидата
сначала завершился до окончания startup в host-only ожидании даты. После
исправления наблюдателя [повторная SNTP/reset проверка обеих прошивок](../../qemu/parity/time-reset-observation-validation-20261017.json)
прошла; новая полная регрессия выполняется отдельно. Не смешивать scoped pass
с успешной полной публикацией или аппаратной приёмкой.
Для каждого оставшегося сценария нужно записать версию/SHA
приложения, дату, шаги, результат и свидетельства. Используйте отдельную
тестовую точку доступа и вымышленные SSID/города; не сохраняйте Wi-Fi пароли,
API-ключи и фото с личными метаданными в отчётах. Прошивку и аппаратные измерения
следует выполнять как отдельную согласованную работу.

| ID | Шаги | Критерий приёмки |
|---|---|---|
| H01 — питание/дисплей | Холодное включение, reset, 20 циклов питания. Проверить цветовые заливки и все темы | Стабильный старт, верные цвета и ориентация; нет пустого/сдвинутого экрана и случайных reset |
| H02 — сеть/setup | Без доступного SSID дождаться setup; подключиться к `Small_TV`; открыть IP и captive portal; ввести тестовые credentials; выключить/включить точку доступа | Настройка доступна, валидные credentials сохраняются; DHCP работает; поведение повторных подключений/перехода в setup соответствует тестам |
| H03 — браузер | В реальном desktop/mobile браузере открыть `/`, `/settings`, `/photo`, `/advanced`; изменять каждое поле, цвет, флаг, анимацию и тему; обновлять страницу | JS выполняется без ошибок; ответы API отображаются; состояние всех контролов совпадает с устройством после reload |
| H04 — сохранение | Изменить все настройки и фото; дождаться debounce; выполнить штатный restart и отключение питания | Все подтверждённые настройки и завершённые фото сохраняются; частичная загрузка не становится валидным фото |
| H05 — время | Управляемый NTP: полночь, воскресенье, конец месяца/года, 29 февраля; 12/24 часа и три даты; несколько стран с DST; отказ первого сервера | Нет устаревших минут/даты; воскресенье подписано; время и переходы соответствуют настроенной POSIX TZ; резервный сервер работает |
| H06 — погода | С тестовым ключом получить реальную погоду; сменить город/страну/ключ во время запроса; затем отключить Интернет и ключ; переключить единицы | Данные появляются и обновляются; ответ старой локации не заменяет новую; ошибка не ломает часы; преобразования температуры/скорости верны |
| H07 — подсветка | Измерить GPIO18 осциллографом на нескольких уровнях и в границах расписания; проверить fade фото при day/night brightness | Реальные частота/duty/полярность соответствуют API и схеме; после fade возвращается выбранная яркость |
| H08 — фото | Загрузить пять безопасных JPEG; маски 0, 1, 31; менять время и маску во время fade; закрыть браузер при загрузке; повторить chunk; загрузить EXIF/progressive/неверные размеры | Порядок/паузы корректны; повреждённые и приватные JPEG не принимаются; тайм-аут освобождает сессию; прочие слоты не повреждаются |
| H09 — параллельная работа | Во время фото/погоды выполнять scan, GET настроек, смену темы и корректный restart; два клиента обращаются к API | Нет deadlock, crash, неограниченных задержек и порчи состояния; повторные запросы не создают вторую upload/restart сессию |
| H10 — длительная работа | 24 часа; периодическое отключение сети; циклы всех тем/анимаций; повторные uploads. Измерить минимум свободной heap и запас stack каждой задачи | Нет panic/watchdog/утечки/необъяснимого постоянного снижения памяти; хватает runtime heap/stack при пиковых операциях |

После завершения native QEMU workload проверяйте **полный** `events.jsonl`, а не
только последние 32 снимка `report.json`:

Для длительного Windows-прогона используйте `tools/runtime_supervisor.ps1`.
Ошибки host-записи и очистка процессов проверяются отдельно:
[RUNTIME_SUPERVISION.md](RUNTIME_SUPERVISION.md).
Он держит точные Process handles workload и UART guard; исчезновение любого
дочернего процесса не становится успешным тестом. При ошибке закрывается только
VM из собственного session.json. Состояние и stdout/stderr сохраняются отдельно
в `<OutputDirectory>-supervisor`; незавершённый raw report не переписывается.
Для фонового запуска:

```powershell
& Small_TV/src/tools/start_runtime.ps1 `
  -YoradioRoot C:/Work/yoRadio -QemuRoot C:/Work/QEMU-ESP32 `
  -OutputDirectory C:/Work/yoRadio/.build/small-tv-parity/new-runtime-24h
```

Выберите новый каталог. По умолчанию — 86 400 гостевых секунд, интервал 15 с,
краткое отключение AP каждые 60 циклов. Для короткого preflight можно передать
`-Cycles 4 -IntervalSeconds 1.2 -OutageEvery 2`. Наличие `status=running` в JSON
не доказывает живой процесс: сверяйте supervisor/workload/guard PID, время старта
и command line через системный process audit. Проверка выживания через границу
assistant turn остаётся отдельным наблюдением. Terminal supervisor pass также
не заменяет полный journal/trend audit и не подтверждает аппаратную приёмку.

`start_runtime.ps1` запускает скрытый supervisor через службу Windows с
`CREATE_BREAKAWAY_FROM_JOB` и проверяет через ядро, что процесс находится вне
Job родительского инструмента. Аргументы передаются без shell. Запись
`<run>-launch.json` сохраняет PID, реальное время создания, команду и хеши
launcher/supervisor. Имя резервируется до запуска: повторный вызов не создаёт
вторую VM и не перезаписывает старые данные. Этот способ переживает выход
родителя; выключение Windows и явная остановка процесса всё равно прервут тест.
Наличие записи запуска не доказывает, что тест продолжает работать.

Обновление JSON состояния supervisor сохраняет старый файл при временной
блокировке переименования читателем Windows и повторяется на следующем heartbeat.
Это относится и к гонке, когда читатель уже закрыл файл к моменту проверки
доступа. Атрибут read-only и реальные запреты доступа остаются ошибками;
терминальная запись состояния никогда не считается успешно отложенной.
Регрессия с настоящими файловыми дескрипторами и проверки завершения процессов:

```powershell
Small_TV/src/tests/runtime_state_io_test.ps1 -OutputDirectory .build/runtime-state-io-new
python Small_TV/src/tests/runtime_supervisor_test.py `
  --output .build/runtime-supervisor-new --dependency-root C:/Work/yoRadio
```

Реальная проверка процесса, точности argv, завершения после выхода родителя,
ошибок запуска и сохранности уже зарезервированного имени:

```powershell
python Small_TV/src/tests/runtime_process_test.py `
  --output .build/runtime-process-new --yoradio-root C:/Work/yoRadio `
  --qemu-root C:/Work/QEMU-ESP32 --dependency-root C:/Work/yoRadio
```

```powershell
python Small_TV/src/tools/analyze_runtime.py `
  --run C:/Work/yoRadio/.build/small-tv-parity/rssi-runtime-24h-20261017 `
  --repository-root C:/Work/yoRadio `
  --start-record C:/Work/yoRadio/Small_TV/qemu/parity/runtime-rssi-h10-start-20261017.json `
  --output C:/Work/yoRadio/.build/small-tv-parity/runtime-analysis-final.json
```

Анализатор читает только файлы и не подключается к ВМ. Он сверяет начальные
идентификаторы и текущие SHA-256, связь app/ELF, полный журнал и его агрегаты,
последовательность HTTP/upload/outage, ROM crosscheck, длительность гостя,
переполнения таймера и независимый UART guard. Выходной файл должен быть новым
и находиться вне каталога прогона. `--diagnostic` разрешает незавершённый журнал;
его нулевой exit code означает успешное чтение, **не** прохождение H10. При
частично записанном `report.json` повторите чтение в новый выходной файл.

Первый гостевой час исключается как прогрев; затем сравниваются медианы heap
в полных часовых окнах при одинаковых фазах темы/GIF/upload/отключений сети.
Период фаз — НОК(20, outage cadence), то есть 60 циклов для текущего H10.
Нужно минимум три полных окна со всеми фазами. Постоянное снижение каждого окна
или сохранённая потеря больше начального разброса требуют исследования.
Постоянный SDK minimum сам по себе не доказывает отсутствие утечки.
`h10_checks_passed` требует завершённых 24 часов, исходного checkpoint и
совпадающего терминального guard; это ограниченный вывод о QEMU workload,
а не аппаратная приёмка или доказательство отсутствия любой возможной утечки.
Гостю выдаётся фиксированная NTP эпоха: календарь/DST проверяются отдельно.

Schema4 также подтверждает реальную обработку погоды. В остановленном госте
читаются только `request_state`, `valid`, `generation`, `humidity` из связанного
ELF/DWARF. При RUNNING/PENDING кеш не читается: его структура могла находиться
посреди копирования. При state=0 worker уже завершил публикацию под mutex;
валидное значение должно содержать синтетическую влажность 67. Записываются
новые поколения, а не только повторные чтения старого валидного кеша. Реальные
запросы к loopback fixture отдельно подтверждают статус 200 и вымышленные
location/key без сохранения URL или содержимого. H10 требует новые успешные
публикации в начале, конце и с промежутками не больше гостевого часа. Это
ограничение длительного workload, не точная спецификация latency живого сервиса.
Старые schema3 журналы читаются в их прежнем объёме; без погодных свидетельств
они не получают новую H10 приёмку. Проверки наблюдателя:
`python Small_TV/src/tests/runtime_weather_test.py`.

Проверки анализатора: `python Small_TV/src/tests/runtime_analysis_test.py`.
Они включают утраченные upload chunks, подменённые агрегаты/идентификаторы,
ложное восстановление сети, reset, усечённый журнал, короткий pending-прогон,
синтетические 24 часа, утечку при постоянном SDK minimum и раздельные фазы сети.

Аппаратный SPI, полярность подсветки, реальное радио и heap/stack не подтверждаются
подменой ESP-IDF API. Гонки задач, DST библиотек, успешная Internet-погода и работа
JavaScript в браузере также остаются отдельными проверками. OTA, звук и SD-карта
не входят в функционал этой восстановленной прошивки и здесь не добавляются.

## Независимые проверки после reset

Проверки загрузки, сети и дисплея разделены; см. [RESET_SUBSYSTEMS.md](RESET_SUBSYSTEMS.md).

## JPEG header acceptance

[133 header cases and real upload checks](JPEG_HEADER_VALIDATION.md) complement the existing public JPEG/DHT gates.
