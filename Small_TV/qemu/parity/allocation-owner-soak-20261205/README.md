# Small TV: владельцы памяти и повторные 30 минут в QEMU

Проверка 5 декабря 2026 года. Observer source:
`a9a1d3e59fe7ba5967b264e1e152664cbdcd1fac`. Application source:
`8cff194af115653d0895094c3b5b312ebd636bf1`, app `298e99a63851…`, ELF `b8b831672455…`.
Применена та же прошивка `firmware/development/small-tv-esp32c2-memory` и тот же
QEMU `2df903276e66…`. Новых подтверждённых ошибок прошивки не выявлено;
дополнительные изменения её production-кода по этим флагам не потребовались.

Полные SHA и перечень evidence: [manifest](../allocation-owner-soak-20261205.json).

## Основной тест

- 1800.15999 guest seconds; 245 циклов, 61 JPEG upload, 1957 HTTP requests,
  12 отключений виртуального AP с реальным guest disconnect/reconnect и HTTP recovery.
- Прежние cadence 5 секунд / outage каждые 20 циклов, guest HTTP bound 6 секунд,
  host watchdog 120 секунд. HTTP/batch максимум — 4.092567 guest seconds.
- Проверены все 246 heap/TCP/owner snapshots. Все три владельца доступны в каждом
  снимке: ни одного busy или подставленного нуля. Источники и входы не менялись.
- Независимый UART guard: один ROM boot, без panic/watchdog/unexpected reset.
  Все три собственные VM и supervised workloads завершены.

Минимум total free heap в снимках — 54968 bytes; сумма исторических минимумов
отдельных heap SDK — 34684 bytes, это не одновременный глобальный минимум.
Минимальный крупнейший свободный блок — 47292 bytes; stack fill `settings` —
332/2048 bytes. На том же app дополнительные наблюдения и другое чередование
задач дают другие sampled minima; это не benchmark с идентичным timing.

## Конкретные владельцы

`runtime_allocation_owners.py` использует DWARF этой ELF и реальные ссылки SDK:

- `next_timeout`: 16-byte `sys_timeo`, только при проверенном idle TCP/IP actor.
  В снимках 6–8 таймеров. Максимум на обычный handler — один, на общий
  `lwip_cyclic_timer` — три, без накопления после Wi-Fi outages.
- `NVSPartitionManager::instance` → Storage → Page → HashListBlock, только при
  свободном настоящем NVS mutex. Запрос блока — 128 bytes, наблюдаемый диапазон —
  1–3 блока. Проверяются links/counts, а не NVS keys, hashes или values.
- HTTPD `httpd_data*` взят из настоящего task-entry argument через HW breakpoint,
  привязан к TCB. Пока HTTPD заблокирован, читаются только scratch pointer и
  requested size. HTTP contents не читаются.

Каждая ссылка сопоставляется с живым allocation из исполненного ROM/linked
TLSF walker. Это назначение владельца по указателю и типу, а не догадка по размеру.
Неизвестная ELF, dangling pointers, циклы, неверные размеры и конфликтующие
owner claims отвергаются. Релевантные SDK sources привязаны хешами.

## Проверка освобождений

Отдельная read-only HW-breakpoint VM прошла 32 цикла и зарегистрировала 3889
завершённых операций, включая 1784 вызова освобождения. Она не входит ни во время,
ни в HTTP/cycle counts основного soak. App flash совпадает побайтно; её UART также
показывает один boot без panic/reset.

| Тип объекта | В начале | Новых объектов | Освобождено | Осталось с живым owner |
| --- | ---: | ---: | ---: | ---: |
| lwIP timeout | 7 | 1461 | 1461 | 7 |
| NVS hash cache | 1 | 4 | 3 | 2 |
| HTTPD parser scratch | 0 | 399 | 399 | 0 |

Освобождения scratch включают переносы `realloc`, при которых прежний объект
освобождается. Registry независимо пересчитан по завершённым entry/return events,
проверены call sites и их реальные machine bytes в этой ELF. Unmatched frees — 0,
потерянных отслеженных allocations — 0. Девять оставшихся объектов подтверждены
через typed live roots, а не объявлены утечками из-за самого факта их существования.

Эти же прямые связи позволяют проверять малые различия ёмкости: 16-byte таймер
может занимать 20/24/28 bytes, а 128-byte cache block — больше запрошенного из-за
неотделимого малого хвоста TLSF. Размер запроса, padding и число объектов учитываются
раздельно. Историческому журналу прежнего теста недостающие callers задним числом
не присваиваются; новые снимки содержат реальные owner references.

## Строгие тренды и остаточная фрагментация

Сохранены все исходные снимки, прогрев 300 секунд, три полных окна по 500 секунд
и все 20 фаз. Total free heap не имеет decline flags. Отдельно прошли 18 проверок
роста: consumed/requested/padding/count для известных компонентов и consumed/count
для неатрибутированной памяти. Трендов роста не обнаружено; неизвестный requested
extent не подменён нулём.

Два исходных largest-block flags сохранены:

| Фаза | Медианы largest block, bytes | Разница | Медианы total free, first→last |
| --- | --- | ---: | --- |
| 10 | 63496 → 63122 → 63072 | 424 | 70936 → 70936 |
| 16 | 65428 → 64764 → 63952 | 1476 | 70956 → 70956 |

Границы участков в восьми центральных снимках удерживают конкретные
208-byte TCP PCB в `FIN_WAIT_2` и 128-byte NVS hash-cache block. Для каждого из
восьми объектов позднее найден настоящий свободный интервал, покрывающий его
прежний адрес; metadata повторно проверены исполнением walker. PCB из цикла 210
попадает в free interval на цикле 212, cache block из цикла 216 — на цикле 219.
Это прямое наблюдение освобождения, дополнительно к исчезновению owner reference.

Host-only геометрия объединения участков при условном освобождении только closing
PCB и cache даёт одинаковый contiguous range 67412 bytes во всех этих снимках.
Это объясняющий расчёт, не измерение изменённой прошивки: guest heap не менялась,
flags не удалены. Изменяется расположение временно занятых объектов, а не возникает
необъяснённая потеря total heap. Реальная фрагментация при живых объектах остаётся.

## Controls, воспроизведение и пределы вывода

Восемь owner evidence controls прошли на всех девяти реальных preflight snapshots:
unknown ELF, bad layout, отсутствующие/лишние/переставленные reads, поддельные
owners/sizes/capacities, циклические ссылки, aliasing и busy NVS. Восемь отдельных
arithmetic controls проверяют одинаковые order statistics, неоднозначность ties,
busy candidates, раздельный requested/padding growth и размер реальных headers.
Независимый replay старого schema 7 preflight также прошёл. Основной preflight:
8 циклов, 64 requests, 2 JPEG uploads и 2 outages. Девять финальных artifact checks
также прошли; их отчёт побайтно совпадает с ранее сохранённым для того же app.

Gzip сохраняет исходные байты с `mtime=0`; manifest содержит compressed/expanded
SHA-256, sizes и исходные относительные пути. Для полного replay нужны точные
ELF, ESP32-C2 rev200 ROM, QEMU и SDK `9a97f6c54ec638111ce55cd36581b3c192f15207`,
сохранённые локально в `.build/` и `.idf/`. Исходные scripts привязаны к этим путям.
Сетевые/HTTP payloads, NVS contents, raw stack contents, raw UART и flash не включены.

Утечек в проверенном сценарии не обнаружено. Это 30 минут native QEMU и отдельный
targeted lifecycle probe, а не доказательство отсутствия любой возможной утечки,
суточной устойчивости или аппаратной приёмки. Неатрибутированная память проверена
по count/consumed trends; её произвольным allocations не назначаются вымышленные owners.
