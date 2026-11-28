# Руководство пользователя AELEV Advance Screening Provider

## Что умеет сервис

Сервис оценивает, соответствует ли сайт заданной тематике и есть ли в материалах признаки его текущей работы. Он принимает собранные страницы и политику отбора, затем возвращает решение с обоснованием и цитатами из этих страниц.

Приложение собирает материалы сайта и передаёт их провайдеру. Провайдер запрашивает оценку у модели, проверяет ответ и возвращает структурированный результат. Приложение решает, как его использовать.

## Что потребуется

Для локальной проверки нужны Docker Engine на Linux или Docker Desktop на macOS, ключ с доступом к модели выбранного выпуска и исходящее HTTPS-подключение к адресу `api.endpoint` из профиля этого выпуска. Для примеров запросов нужны `curl` и Python 3. Команды выполняются на машине с Docker, из корня клонированного репозитория `AELEVAdvanceScreeningProvider`. [Профиль исполнения](provider.lock.json)

Создайте файл `.env.local` из [шаблона](.env.local.example). Повторное выполнение сохраняет его содержимое.

```sh
if [ ! -e .env.local ] && [ ! -L .env.local ]; then
    (umask 077; set -C; cat .env.local.example > .env.local)
fi
chmod 600 .env.local
```

Откройте `.env.local` в редакторе и замените значение-заполнитель после `=` ключом доступа к модели выбранного выпуска. Имя переменной возьмите из шаблона. Файл исключён из Git.

## Первый запуск

Соберите и запустите один контейнер. В примере HTTP доступен на `127.0.0.1:18485` для проверки с этой машины. Для подключения с других машин используется [сетевое размещение](#сетевое-размещение).

```sh
docker build --target runtime -t aelev-advance-screening-provider:local . &&
    credential_dir="$HOME/.config/aelev/advance-screening-provider-local" &&
    install -d -m 700 "$credential_dir" &&
    install -m 640 -g "$(id -g)" .env.local "$credential_dir/credential.env" &&
    docker run --detach --rm --name aelev-advance-screening-provider-local \
        --publish 127.0.0.1:18485:18485 \
        --env AELEV_PROVIDER_INSECURE_HTTP=1 \
        --read-only --tmpfs /tmp:rw,size=16m,mode=1777 \
        --cap-drop ALL --security-opt no-new-privileges \
        --group-add "$(id -g)" \
        --mount "type=bind,source=$credential_dir/credential.env,target=/run/secrets/provider/credential.env,readonly" \
        aelev-advance-screening-provider:local
```

`/healthz` проверяет, что процесс отвечает. `/readyz` даёт HTTP 200 и `{"status":"ready"}`, когда провайдер готов принимать запросы на анализ. При HTTP 503 причину ищите в поле `detail`. Обе проверки выполняются без вызова модели.

```sh
curl --include http://127.0.0.1:18485/healthz
curl --include http://127.0.0.1:18485/readyz
```

## Первый запрос

Выполните из того же каталога. Пример вычисляет `release_digest` из файла `release.json` выбранного выпуска и отправляет синтетические материалы. Запрос вызывает вычислительный API и может расходовать квоту.

```sh
python3 - <<'PY'
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen
from datetime import datetime, timezone

base_url = "http://127.0.0.1:18485"
model_input = {
    "unit": "SITE",
    "semantic_profile": "site-relevance-evidence-v2",
    "policy_ref": "sha256:" + "1" * 64,
    "observed_at": datetime.now(timezone.utc).isoformat(),
    "site_url": "https://example.test/",
    "policy": {"subject": "Открытые данные об уровне воды в реках"},
    "documents": [{
        "url": "https://example.test/",
        "text": "Служба наблюдения работает и ежедневно публикует данные об уровне воды в реках.",
    }],
}

with urlopen(base_url + "/readyz", timeout=10) as response:
    if json.load(response) != {"status": "ready"}:
        raise SystemExit("Провайдер не готов")

release_digest = "sha256:" + hashlib.sha256(Path("release.json").read_bytes()).hexdigest()

request = Request(
    base_url + "/v1/analyze",
    data=json.dumps({
        "schema_version": 1,
        "owner": "advance-screening",
        "task": "SITE_RELEVANCE",
        "request_id": "local-example-1",
        "release_digest": release_digest,
        "input": model_input,
    }).encode(),
    headers={"Content-Type": "application/json"},
)
with urlopen(request, timeout=250) as response:
    print(response.status, response.read().decode())

PY
```

При HTTP `200` результат находится в `output`. Поле `outcome` содержит `ACCEPT` (подходит), `REJECT` (отклонён) или `REVIEW` (нужна проверка). Состояние сайта, обоснование и цитаты находятся в `model_response`.

Для остановки выполните `docker stop aelev-advance-screening-provider-local`. Если нужно заменить ключ, остановите этот контейнер, измените `.env.local` и повторите блок запуска.

## Как подключить своё приложение

Отправляйте `POST /v1/analyze` с JSON из шести полей `schema_version`, `owner`, `task`, `request_id`, `release_digest` и `input`. Используйте `schema_version: 1`, `owner: "advance-screening"` и `task: "SITE_RELEVANCE"`. Приложение задаёт идентификатор запроса. `release_digest` — хеш выбранного файла `release.json`, который можно сверить с `release_digest` в заголовке `X-AELEV-Compute-Readiness` ответа `GET /readyz`. Хеш образа Docker задаётся отдельно при установке. [Формат запроса и ответа](contracts/opaque-compute-v1.json)

В рабочем запросе передайте в `input` профиль `site-relevance-evidence-v2`, `unit: SITE`, реальную ссылку `policy_ref`, время сбора `observed_at` с часовым поясом, политику и собранные `documents` в формате `{url,text}`. Добавляйте ссылку сайта и сведения о полноте сбора, если они есть у вашего приложения. [Схема входных данных и результата](contracts/site-relevance-evidence-v2.json)

Сохраняйте `request_id` у себя, чтобы связать ответ с заданием. Для проверки готовности используйте `GET /readyz`. Живость процесса проверяйте через `GET /healthz`. Доступ к модели и квота проверяются при первом запросе.

### Сетевое размещение

Для установки в AELEV используйте вычислительную станцию Advance Screening из AELEVDiscoveryResearchPlatform. На узле провайдера укажите образ, адрес, порт и путь к файлу ключа в настройках станции. Из каталога соответствующего сервиса выполните `doctor`, `prepare`, `start` и `status` по инструкции. [Команды и настройки станции](https://github.com/sapogov1978/AELEV-discovery-research-platform/blob/main/services/discovery-engine/advance-screening/USER_MANUAL.md#подготовка-provider)

Для своего сетевого клиента настройте HTTPS-адрес провайдера, доверенный центр выдачи и клиентский сертификат с ключом. Используйте те же пути и JSON. Взаимная проверка сертификатов разрешает запросы настроенному клиенту и защищает передаваемые материалы. [Настройка сертификатов для сетевого размещения](docs/adr/0003-owner-managed-mtls-lifecycle.md)

## Ошибки и что делать

Для локального примера посмотреть сообщения можно командой `docker logs --tail 50 aelev-advance-screening-provider-local`.

| Что видно | Что это значит и что проверить |
|---|---|
| Клиент не может подключиться | Проверьте, запущен ли контейнер, и сверьте адрес и порт. |
| `BLOCKED` / `PROVIDER_CREDENTIAL_UNREADABLE` | Провайдер не прочитал ключ. Сверьте имя переменной с шаблоном, проверьте значение ключа, путь к файлу и права на него. |
| `404` или `405` | Проверьте путь, метод и версию образа. Для анализа используется `POST /v1/analyze`. |
| `422 ASC_PROVIDER_REQUEST_INVALID` | Проверьте поля запроса, `release_digest` и версию входных данных. |
| `503 PROVIDER_BUSY` | Провайдер уже выполняет запрос. Повторите с паузой. |
| `503 PROVIDER_DEADLINE_EXCEEDED` | Время обработки истекло. Проверьте соединение с вычислительным API и объём материалов. |
| `503 PROVIDER_RUNTIME_UNAVAILABLE` | Проверьте исходящий HTTPS, действительность ключа, доступ к модели и квоту проекта. |
| `503 PROVIDER_OUTPUT_LIMIT_EXCEEDED` | Модель не завершила ответ. Уменьшите объём передаваемых материалов. |
| `503 PROVIDER_RUNTIME_RESPONSE_INVALID` | Ответ модели не прошёл проверку. Если ошибка повторяется, передайте сопровождающему код, время и `request_id`. |
| Ошибка при установлении HTTPS-соединения или `503 PROVIDER_TLS_IDENTITY_UNAVAILABLE` | Для сетевой установки проверьте адрес и данные подключения у администратора станции. |
