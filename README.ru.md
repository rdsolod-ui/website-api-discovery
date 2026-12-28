![Website API Discovery](docs/cover.png)

# Website API Discovery

[English](README.md) · [Скачать v1.1.0](https://github.com/rdsolod-ui/website-api-discovery/releases/tag/v1.1.0) · [Лицензия MIT](LICENSE)

**Сверьте прайс с витриной. Следующие выгрузки запускайте без нейросети.**

Навык для Codex и Claude Code помогает найти опубликованный источник цен, проверить нужные позиции и повторить выгрузку с помощью Python. Для работы с сайтом он использует уже подключенный Browser MCP. На выходе вы получаете файл настроек, команду для повторной проверки и таблицу с выбранными артикулами.

При испытании на открытом каталоге 16 из 20 цен совпали точно. Еще четыре магазин показывал в целых рублях, а прайс содержал копейки. Строгая проверка остановилась и указала позиции. При явном округлении до рублей все четыре значения совпали с витриной. В выгрузке сохранились копейки.

## Что изменилось в цене

В версии 1.1.0 можно сравнить два наблюдения по одному поставщику. Клиент проверяет артикулы, валюту, единицы и условия продажи. Если состав выборки изменился, он перечислит пропуски и новые позиции. При сбое источника прошлые файлы сохраняются.

Пример из исходного кода работает без сети. Цена A выросла на 10%, B снизилась на 5%, C осталась прежней. Для каждого запуска укажите новое имя файла.

~~~sh
cd plugins/catalog/skills/website-api-discovery
python scripts/history.py references/demo/before.json references/demo/after.json --out changes.json
~~~

Для таблиц и динамических калькуляторов добавлены функции на Node.js 20+. Агенту нужны подключенный Browser MCP и проверенные элементы конкретного сайта. Он выбирает вариант один раз и дожидается результата для нужной модели. Цены только с экрана остаются предварительными. Файл .pyz работает с прайсами. Функции мониторинга входят в полные пакеты навыка и плагина. [Примеры и ограничения](plugins/catalog/skills/website-api-discovery/references/monitoring.md)

## Установка

Для проверки сайта подключите [Browser MCP](https://browsermcp.io/docs) к своему браузеру. Для чтения выгрузок достаточно Python 3.11 или новее. Навык не добавляет второй сервер, не меняет настройки агента и не запускает задания по расписанию.

**Codex.** Отправьте команду встроенному установщику.

```text
$skill-installer install https://github.com/rdsolod-ui/website-api-discovery/tree/v1.1.0/plugins/catalog/skills/website-api-discovery
```

Можно [скачать ZIP навыка](https://github.com/rdsolod-ui/website-api-discovery/releases/download/v1.1.0/website-api-discovery-1.1.0.zip) и распаковать в `~/.agents/skills/`. Проверьте, что внутри папки `website-api-discovery` есть `SKILL.md`. Используйте один способ установки.

**Claude Code.** Выполните две команды в чате.

```text
/plugin marketplace add rdsolod-ui/website-api-discovery
/plugin install catalog-check@website-api-discovery
```

Вызовите `/catalog-check:website-api-discovery`. Если нужен отдельный навык без плагина, распакуйте ZIP навыка в `~/.claude/skills/` и вызывайте `/website-api-discovery`.

**Если Claude Code не видит Git на Windows.** Скачайте [ZIP плагина](https://github.com/rdsolod-ui/website-api-discovery/releases/download/v1.1.0/catalog-check-1.1.0.zip) и запустите сеанс из папки загрузки.

```sh
claude --plugin-dir ./catalog-check-1.1.0.zip
```

Для постоянной установки без Git скачайте [исходный архив версии](https://github.com/rdsolod-ui/website-api-discovery/archive/refs/tags/v1.1.0.zip). Распакуйте его и назовите папку с исходниками `catalog-source`. В каталоге, где она лежит, выполните команды ниже. Сохраните папку после установки.

```sh
claude plugin marketplace add ./catalog-source
claude plugin install catalog-check@website-api-discovery
claude plugin details catalog-check
```

**Claude с загрузкой навыков.** В [поддерживаемом интерфейсе](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills) используйте ZIP навыка. Загрузка архива сама по себе не подключает ваш Chrome. Для проверки сайта нужен доступ к инструменту Browser MCP.

## Пример запроса

> Используй $website-api-discovery. На сайте <адрес> выбери десять заданных артикулов. Сверь цену за штуку с официальной выгрузкой в той же валюте и комплектации. Покажи пропуски и округления. Оставь мне команду для повторной проверки. Не входи в кабинет и не отправляй формы.

## Проверка без интернета

Из [папки навыка](plugins/catalog/skills/website-api-discovery) запустите пример с тремя вымышленными товарами. В Windows вместо `python` можно использовать `py -3`.

```sh
python -B scripts/catalog.py references/demo/recipe.json --input references/demo/page1.json --input references/demo/page2.json --screen references/demo/screen.json --out first-check
```

В новой папке появятся `items.csv` и `report.json`. В примере ожидаются три совпадения на двух страницах.

- `matched` означает точное совпадение всех выбранных цен с переданными значениями витрины.
- `display_match` означает совпадение с учетом явно заданного округления. В отчете есть обе суммы.
- `candidate` означает, что выгрузка прочитана, но ее еще не сверили с экраном.
- `stopped` означает остановку. Например, если пропал артикул, страница повторилась или изменилась цена.

## Повторная выгрузка

Скачайте [Python-клиент](https://github.com/rdsolod-ui/website-api-discovery/releases/download/v1.1.0/catalog-1.1.0.pyz) и [контрольные суммы](https://github.com/rdsolod-ui/website-api-discovery/releases/download/v1.1.0/SHA256SUMS). Замените домен в примере и используйте сохраненные настройки своего источника. Предыдущий отчет должен относиться к той же выборке и иметь статус совпадения.

```sh
python catalog-1.1.0.pyz recipe.json --allow-host example.org --previous first-check/report.json --out next-check
```

Для нового сравнения с витриной добавьте `--screen screen.json` с независимо собранными ценами. Если витрина явно показывает целые единицы, после строгой проверки можно отдельно проверить `--display-decimals 0`. Не переносите суммы из прайса в контрольную выборку.

## Чем отличается от аналогов

| Задача | Что выбрать |
| --- | --- |
| Проверять фиксированный список товаров по открытому JSON, CSV или XLSX | Website API Discovery. Сравнение с экраном, отдельный учет округления и сохранение прошлого результата входят в процесс. |
| Сверять цены в таблице или калькуляторе | Website API Discovery. Для конкретного сайта нужны проверенные поля, формула и условия расчета. |
| Сгенерировать клиент под произвольную задачу на разных языках | [Reverse API Engineer](https://github.com/kalil0321/reverse-api-engineer). Перед запуском проверьте обращение с данными авторизации и права агента. |
| Извлечь данные со страниц по заданной схеме | [Firecrawl](https://docs.firecrawl.dev/features/llm-extract). Подходит, когда у сайта нет подходящей выгрузки. |
| Написать обход сайта со своей логикой | [Scrapy](https://docs.scrapy.org/en/latest/topics/selectors.html). Состав и проверки задает разработчик. |

Для повторных чтений открытого прайса наш клиент обходится без модели, ключей и пользовательской сессии. На этапе изучения сайта агент и Browser MCP работают с теми правами, которые вы им дали. Проверяйте правила сайта и разрешение на сбор. Навык не обходит ограничения, не работает с личными кабинетами и не подтверждает полноту всего каталога по нескольким товарам.

[Подробное сравнение и испытания](docs/comparison.md) · [Формат настроек](plugins/catalog/skills/website-api-discovery/references/guide.md) · [Ограничения](SECURITY.md)
