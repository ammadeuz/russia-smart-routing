# Russia Smart Routing

Каталог для **Forkozz в StressOzz/Zapret-Manager**. Разделяет большую базу блокировок и геоблокировок, списки конкретных сервисов и маршруты по IP. Сборка выполняется на GitHub.

## Подключение

В Forkozz откройте **«Сервисы» → «Добавить свой список»** и укажите URL каталога:

```text
https://raw.githubusercontent.com/ammadeuz/russia-smart-routing/main/public/lists.json
```

Каталог добавляет плитки для выбора в секциях. Плитки не включаются автоматически. Если совпавшие правила относятся к разным секциям, действует приоритет секций Forkozz. Extended IP подключается отдельно.

## Состав первого снимка

Снимок Tachyon от **4 декабря 2026, 20:46 UTC**. Число в таблице относится к положительным правилам. `.lst` показывает полные типизированные записи, включая маски исключений. `.json` с тем же именем содержит точные выражения sing-box. Каталог использует `.srs` для доменов и отдельные текстовые файлы `*_ipv4.lst` для IP. Таблица учитывает IPv4 и IPv6 в полных наборах; автоимпорт IP в Forkozz загружает только IPv4.

| Плитка | Правила | Источник и примеры | Полный текст |
|---|---:|---|---|
| Universal | 74 138 | `russia_inside`, `block`, `geoblock`, `refilter`, `antifilter`. Например, `youtube.com`, `notion.so`. | [Universal](public/universal.lst) |
| YouTube и YouTube Music | 183 | Tachyon `youtube` и явный `music.youtube.com`. Включает `googlevideo.com`, `ytimg.com`, `youtubei.googleapis.com` и `ggpht.com`. | [YouTube](public/youtube.lst) |
| Telegram | 27 | `telegram`. Например, `t.me`, `telegram.org`, `telegra.ph`. | [Telegram](public/telegram.lst) |
| Discord | 29 | `discord`. Например, `discord.com`, `discord.gg`, `discord.media`. | [Discord](public/discord.lst) |
| AI | 456 | `ai_all`. ChatGPT, Claude, Gemini, другие платформы и их зависимости. Сохраняется точечный regex Web PubSub для ChatGPT. | [AI](public/ai_all.lst) |
| Meta | 487 | `meta`. Instagram, Facebook, Threads, Messenger и Oculus, включая медиа и домены из upstream. | [Meta](public/meta.lst) |
| WhatsApp | 9 | `whatsapp`. Например, `whatsapp.com`, `whatsapp.net`, `wa.me`. | [WhatsApp](public/whatsapp.lst) |
| Signal | 6 | [Справка Signal](https://support.signal.org/hc/en-us/articles/360007320291-Firewall-and-Internet-settings). `signal.org` и пять доменов вспомогательных функций. | [Signal](public/signal.lst) |
| GitHub | 60 | `github`. `github.com`, `githubusercontent.com`, `githubassets.com`, отдельный regex для релизов. Общий суффикс GitHub Pages `github.io` отфильтрован. | [GitHub](public/github.lst) |
| OpenCode | 1 | `opencode.ai` и поддомены по [документации OpenCode](https://opencode.ai/docs/providers/). Внешние провайдеры выбираются отдельно. | [OpenCode](public/opencode.lst) |
| Hugging Face | 49 | `huggingface`. Например, `huggingface.co`, `hf.co`. | [Hugging Face](public/huggingface.lst) |
| X и Reddit | 38 | `twitter` + `reddit`. Например, `x.com`, `twimg.com`, `reddit.com`. | [X и Reddit](public/social.lst) |
| Spotify, Twitch и TikTok | 117 | `spotify` + `twitch` + `tiktok`. Сайты, API и источники медиа из Tachyon. | [Медиа](public/media.lst) |
| Essential IP | 593 | Сети из Telegram, Discord и Meta. Tachyon использует в том числе [список Telegram](https://core.telegram.org/resources/cidr.txt), AS49544 и адреса голосовых серверов Discord, AS32934 и GeoIP Facebook. | [Essential IP](public/essential_ip.lst) |
| Extended IP | 11 903 | `refilter` + `antifilter` + IP из `twitter`. Вычтены Essential IP, выбранные диапазоны инфраструктуры и IP из применимых белых списков. | [Extended IP](public/extended_ip.lst) |

Актуальные числа, примеры, хеши, точный коммит upstream и состав плиток доступны в [manifest.json](public/manifest.json). В [provenance.json](public/provenance.json) указаны источники каждого доменного правила и исходные CIDR для каждого итогового CIDR. Там же перечислены исключённые записи и маски. [diff.json](public/diff.json) содержит полные добавления и удаления по каждой плитке относительно предыдущей успешной публикации. У первого снимка поле предыдущего коммита равно `null`.

## Сравнение с Tachyon

| Источник | Точные имена и суффиксы | Сколько отсутствует в Russia Inside | CIDR IPv4 / IPv6 в источнике |
|---|---:|---:|---:|
| Russia Inside | 73 308 | 0 | 0 / 0 |
| Block | 998 | 213 | 0 / 0 |
| Geoblock | 1 194 | 5 | 0 / 0 |
| Re:filter | 72 849 | 657 | 13 652 / 0 |
| Antifilter | 419 | 86 | 807 / 4 |

У Block и Geoblock 151 общий суффикс, 2 041 в объединении и 218 за пределами Russia Inside. Эти числа сравнивают записи одинакового типа. Наследование через родительский суффикс может увеличивать фактическое покрытие. Манифест включает матрицу точных совпадений, списки отличий от Russia Inside и отдельную направленную матрицу покрытия положительных доменных правил без учёта regex и отрицательных масок. Например, 15 положительных правил YouTube дословно совпадают с Universal. Списки сервисов сохранены самостоятельными, чтобы отдельная плитка работала при выключенном Universal.

## Политика обработки и исключения

- Сборщик читает типизированный JSON Tachyon и отдельные файлы CIDR. Если IP есть в обоих представлениях, проверяет равенство. Указанные в отчёте исходники привязаны к одному коммиту. Для дальнейшей атрибуции смотрите [источники Tachyon](https://github.com/Dushnilin/tachyon-lists/blob/dff59c28d828c2ccb64c12b49af248322ecf1cd3/sources.json).
- `domain` совпадает только с именем. `domain_suffix` без точки совпадает с именем и его поддоменами, а ведущая точка оставляет только поддомены. Регулярные выражения сохраняются. Дубли одного типа объединяются с сохранением всех источников. Родительские и дочерние записи остаются видимыми.
- Universal исключает 105 уникальных правил `domain_keyword`, поскольку они совпадают с произвольной подстрокой. Точные домены, суффиксы и пять точечных regex из этого источника остаются в обработке. Список исключённых ключевых слов и общих корней опубликован в provenance. Например, целиком не маршрутизируются `googleapis.com`, `gvt1.com`, `gvt2.com`, `pages.dev`. Имена дочерних серверов, если они явно есть в исходных данных, сохраняются. Ни `.ru`, ни `.su` не исключаются целиком.
- `ru_whitelist` и `ru_only_inside` применяются как доменные суффиксы. Правило внутри исключения отбрасывается. Если широкий положительный суффикс или regex может зацепить прямой домен, сборщик добавляет отрицательное условие внутри прокси-набора. Ключевые слова белого списка не применяются как широкие исключения. Встроенная вкладка Forkozz **«Исключения»** имеет приоритет над сервисными маршрутами и подходит для собственных исключений. Импорт произвольного каталога `lists.json` создаёт плитки сервисов, поэтому плитки **Direct** здесь нет. Отдельный импорт Tachyon имеет специальную обработку `recommended_action=direct`; это другой парсер.
- IP-сети объединяются только при точном сохранении множества адресов. Политика вычитает пересечения с сетями Cloudflare, CloudFront, Hetzner, OVH и DigitalOcean из соответствующих файлов Tachyon. Эти файлы служат масками и не входят в прокси-каталог. Extended IP дополнительно вычитает IP из `ru_whitelist`, `ru_only_inside` и Essential IP. Сервисные сети имеют приоритет перед региональной белой IP-базой, чтобы сохранять доступ к приложениям. Domain и IP остаются независимыми: совпадение по IP может захватить соседний домен на общем адресе. В явных исключениях для сайта указывайте домен. В базе нет `ru_blocked_all` и самостоятельных прокси-списков для CDN либо хостингов. Extended IP всё же содержит отдельные адреса CDN и облаков из источников, у которых нет полной карты владельцев.
- Точечные списки наследуют состав Tachyon, включая вспомогательные домены и отдельные домены, чья необходимость не проверялась запросами. Поиск по [полному manifest](public/manifest.json) и спискам показывает точное совпадение. Фактическая доступность зависит от сети, DNS, настроек маршрутизации, поддержки IPv6 и транспорта VPN.

## Совместимость

Проверен Zapret-Manager [432385d](https://github.com/StressOzz/Zapret-Manager/blob/432385d796bf177140163ea824f98d9142320ec2/ZapretManager_LuCI.sh#L31152) и NetShift [95cbcc5](https://github.com/yandexru45/netshift/blob/95cbcc5f259390a2904775ea7c0ea0844e1d3afb/netshift/files/usr/bin/netshift#L8032).

| Вход | Как его читает Forkozz |
|---|---|
| Каталог | Объект `lists.json` с массивами `domain_lists` и `categories`. Запись содержит `id`, `name_ru`, `source`, `source_name` и `format`. Для `format: "srs"` используется абсолютный HTTPS `url`. Для текста менеджер берёт `base_url + "/" + file`. `same_as_ip[0]` может связать доменную плитку с IP, в этом каталоге плитки независимы. |
| Доменный SRS | `domain_lists` создаёт ссылку `s:`. NetShift добавляет её к маршруту и правилам DNS секции. |
| IP в каталоге | `categories` с `format: "lst"` создаёт ссылку `l:`. Парсер доменов пропускает строки CIDR, парсер подсетей загружает IPv4. Полные IP-наборы IPv4 и IPv6 в формате SRS можно использовать в клиентах с отдельным полем наборов подсетей. |
| Текст и `.lst` | Менеджер принимает простые домены и IPv4 для проверки отдельного URL. Обычное имя читается как суффикс, а дальнейший разбор типизированных префиксов зависит от версии. Текстовый импорт не представляет отрицательную маску этого проекта. Для установки используйте каталог. Обычные `.lst` с типизированными строками предназначены для просмотра; файлы `*_ipv4.lst` содержат только CIDR без префиксов. |

SRS публикуются в [версии формата 3](https://sing-box.sagernet.org/configuration/rule-set/source-format/) со сборщиком sing-box 1.12.14. Доменные и IP-правила не смешиваются в одном файле. Проверены импорт каталога фактическим AWK-парсером Zapret-Manager, компиляция и декомпиляция всех SRS, проверки совпадений sing-box, исключений и CIDR. Потребление памяти и работа приложений на устройствах не измерялись.

Если ранее были включены IP-плитки версии SRS, снимите их выбор и примените настройки. Обновите импорт каталога, затем включите нужные плитки заново. В сохранённой секции не должно остаться ссылок на `essential_ip.srs` и `extended_ip.srs`. Forkozz может подключить такие ссылки в том числе к DNS, что приводит к отказу запуска при [современных правилах DNS sing-box](https://sing-box.sagernet.org/migration/#migrate-address-filter-fields-to-response-matching).

## Сборка и публикация

Python 3.10+ и [sing-box 1.12.14](https://github.com/SagerNet/sing-box/releases/tag/v1.12.14). Для локальной проверки:

```sh
git clone --depth 1 https://github.com/Dushnilin/tachyon-lists ../tachyon-lists
python3 -m unittest discover -s tests -v
python3 build.py --upstream ../tachyon-lists --previous public --out ../candidate \
  --base-url https://raw.githubusercontent.com/ammadeuz/russia-smart-routing/main/public
python3 tests/smoke.py ../candidate
```

Автоматизация запускается в 17-ю минуту каждых шести часов по UTC и вручную в **Actions → Rebuild catalog**. GitHub может сдвигать время запуска. Пустой источник, несоответствие заявленным числам, изменение количества более чем на 30%, аномально большое добавление/удаление записей, слишком широкий CIDR или ошибка компиляции останавливают публикацию. Новая версия попадает в ветку одним коммитом только после проверок. При ошибке ссылки продолжают отдавать предыдущую версию. Для проверки аномалии просмотрите показатели источника, проверьте конкретный коммит Tachyon и исправьте причину перед повторным запуском. Для отката используйте предыдущий Git-коммит каталога.

Для зеркала создайте новый публичный репозиторий, положите в его корень содержимое этого проекта, включите Actions и один раз запустите **Rebuild catalog** с ветки по умолчанию. Workflow автоматически подставит своё имя репозитория и ветку. Если Actions запрещены политикой GitHub, пересоберите каталог вручную с соответствующим `--base-url`, положите проверенный результат в `public/` и отправьте один Git-коммит. URL для менеджера имеет форму `https://raw.githubusercontent.com/OWNER/REPO/BRANCH/public/lists.json`.
