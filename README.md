# Russia Smart Routing

Одна плитка маршрутизации для Forkozz в StressOzz/Zapret-Manager. Она объединяет домены и проверенные сервисные подсети.

## Подключение

В Forkozz откройте **«Сервисы» → «Добавить свой список»** и вставьте:

```text
https://raw.githubusercontent.com/ammadeuz/russia-smart-routing/main/public/lists.json
```

Включите **Russia Smart Routing** в нужной VPN-секции. При переходе со старого каталога сначала снимите старые плитки и примените настройки. Затем удалите старый импорт из «Моих списков» и добавьте каталог по тому же URL. В конфигурации не должны остаться ссылки на прежние отдельные списки.

## Состав

| Группа | Правила |
|---|---|
| Блокировки и геоблок | Доменные правила из Tachyon `russia_inside`, `block`, `geoblock`, Re:filter и Antifilter с исключениями проекта. |
| Видео и музыка | YouTube, YouTube Music и Spotify. Включены `googlevideo.com`, `ytimg.com`, API YouTube и известные серверы Spotify. |
| Мессенджеры и соцсети | Telegram, Meta (Facebook, Messenger, Instagram, Threads и Oculus), WhatsApp и X. Включены опубликованные сервисные подсети Telegram, Meta и X и снимок маршрутов WhatsApp AS11917. |
| Разработка | GitHub, Raw, Pages, контейнерный реестр, Copilot, Actions и известные хосты загрузок и артефактов. |
| AI и создание контента | ChatGPT, Claude, Gemini, Grok, Perplexity, OpenRouter, Cursor, DeepSeek, Qwen, Kimi и другие сервисы Tachyon. Adobe, Figma, Canva, CapCut, Pippit и сервисы генерации видео и звука. |
| Независимые СМИ | Категория Tachyon `news` и дополнения, включая домены Медузы, Медиазоны, Новой газеты Европа, Дождя, The Insider, Важных историй и других редакций. |
| Подкасты | Apple Podcasts, Spotify, Amazon Music, Wondery, Pocket Casts, Overcast, Castbox и каталоги AntennaPod: Podcast Index, gpodder.net и fyyd. Хосты RSS и аудио включают Acast, Megaphone, ART19, Omny, Simplecast, Libsyn, Podbean, Buzzsprout, RSS.com, Transistor, Mave и другие, а также известные адреса перенаправлений к аудио. Сохранены RSS и аудиохосты Медузы и Либо/Либо. |

Исключения каталога охватывают **Google Play, Reddit, Twitch, TikTok, Discord, Signal, OpenCode и Hugging Face**, в том числе если их хосты пришли из универсальной базы или групп AI. Для Google Play исключены домены магазина, API и загрузок, включая `gvt1.com` и `gvt2.com`. Потоки YouTube на `googlevideo.com` остаются в наборе. Общий хост `lh3.googleusercontent.com` исключён. Если другой сервис или глобальное правило Forkozz уже направляет исключённый сайт в VPN, используйте вкладку **«Исключения»** для принудительного прямого маршрута.

Подкаст может использовать собственный сайт или отдельный сервер аудио. Каталог охватывает известные платформы, RSS-хосты и перенаправления, а не произвольный URL выпуска. Для Apple добавлены домены Podcasts и точный хост поискового API `itunes.apple.com`. Этот хост обслуживает и другие запросы к каталогу Apple; поддомены iTunes, App Store и iCloud этим правилом не охватываются. [Распространение через Apple Podcasts](https://podcasters.apple.com/support/5108-how-apple-podcasts-distributes-your-shows-to-listeners) · [Поиск в AntennaPod](https://antennapod.org/documentation/getting-started/subscribe).

Сеть CapCut может использовать общую инфраструктуру ByteDance и TikTok. Включены выделенные домены CapCut и его медиасерверов. Общие подсети CDN и хостингов и TikTok целиком в каталог не входят. Для GitHub Actions и подкастов применяются адреса известных хостов, поскольку перенаправление целых сетей Azure, AWS или Cloudflare захватило бы посторонние сервисы. Маршруты не управляют страной аккаунта, лицензиями, доступом к закрытым лентам или политикой VPN.

## Файлы и проверка

- [Каталог](public/lists.json) связывает `universal.srs` и `service_ip_ipv4.lst` в одну плитку через `same_as_ip`. Forkozz импортирует подсети из простого IPv4-файла, чтобы IP-набор не попал в DNS как удалённый SRS.
- [Полный текст доменных правил и исключений](public/universal.lst), [IPv4 для Forkozz](public/service_ip_ipv4.lst), [полный текст IPv4 и IPv6](public/service_ip.lst). Для клиентов с отдельной настройкой IP-наборов доступны [JSON](public/service_ip.json) и [SRS](public/service_ip.srs) с IPv4 и IPv6. Возможности роутера и транспорта VPN определяют фактическую работу IPv6, звонков и потокового видео.
- [Манифест](public/manifest.json) хранит актуальное число записей, версии и хеши файлов. [Provenance](public/provenance.json) показывает источники доменов и входные CIDR для каждой итоговой подсети. [Diff](public/diff.json) содержит добавленные и снятые правила. [Политика сборки](policy.json) перечисляет группы, источники и исключения.
- Маршруты WhatsApp AS11917 сверены по [RIPEstat](https://stat.ripe.net/data/announced-prefixes/data.json?resource=AS11917) и [ARIN RDAP](https://rdap.arin.net/registry/autnum/11917). Дата снимка приведена в манифесте. Сборка обновляет Tachyon автоматически. Дополнения в политике, включая этот снимок, пересматриваются отдельно.
- Проверки используют парсер Zapret-Manager и sing-box. Проверяются наличие одной плитки, привязка файла IPv4, примеры совпадений сервисов и исключений, а также обратное декодирование SRS и равенство IPv4-экспорта полному IP-набору для IPv4. Проверка совпадений не измеряет доступность сайтов из конкретной сети.

## Сборка

Требуются Python 3.10+ и [sing-box 1.12.14](https://github.com/SagerNet/sing-box/releases/tag/v1.12.14).

```sh
git clone --depth 1 https://github.com/Dushnilin/tachyon-lists ../tachyon-lists
python3 -m unittest discover -s tests -v
python3 build.py --upstream ../tachyon-lists --previous public --out ../candidate \
  --base-url https://raw.githubusercontent.com/ammadeuz/russia-smart-routing/main/public
python3 tests/smoke.py ../candidate
```

GitHub Actions проверяет обновления каждые шесть часов по UTC. Пустые источники, неожиданные изменения размера, ошибки преобразования и провал тестов останавливают публикацию. Предыдущая рабочая версия остаётся доступной.
