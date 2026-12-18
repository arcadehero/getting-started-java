# Развитие учебного проекта UI-автотестов

Задание и критерии фаз описаны в учебном файле `docs/homework.md` в исходной рабочей копии.

## Фаза 0 — Baseline

**Статус:** выполнена 17 декабря 2026 года в ветке `homework1`, исходный коммит `09be4d9`.

В [build.gradle](../../build.gradle) подключён JUnit Platform, Java toolchain пока не зафиксирован. Единственный [тест](../../src/test/java/tests/SearchTests.java) открывает поиск GitHub, вводит `qa.guru` и ожидает `QA.GURU` в результатах. По истории Git, `299eca9` перевёл тест на GitHub, а `09be4d9` исключил результаты сборки из репозитория. В [.gitignore](../../.gitignore) указаны `.gradle/` и `build/`.

| Команда | Фактический результат |
| --- | --- |
| `java -version` | Amazon Corretto OpenJDK 21.0.8, сборка `21.0.8+9-LTS`. |
| `.\gradlew.bat --version` | Gradle 9.0.0, JVM запуска и демона — Corretto 21.0.8. |
| `.\gradlew.bat --console=plain dependencies --configuration testRuntimeClasspath` | `BUILD SUCCESSFUL`. Selenide 7.18.2, Selenium 4.49.0, JUnit Jupiter и JUnit Platform Launcher 6.1.3. Версия Launcher разрешилась через JUnit BOM. |
| `.\gradlew.bat --console=plain test --info` | `BUILD SUCCESSFUL in 15s`. Gradle выполнил компиляцию и задачу `:test`. `SearchTests.successfulSearchTest()` прошёл без изменений исходного кода. |

Для запуска использован Gradle Wrapper, уже присутствовавший в рабочей копии как незакоммиченные файлы. Подготовка и проверка контрольной суммы Wrapper относятся к фазе 1. При первом вызове `--version` песочница заблокировала создание файла блокировки в пользовательском кэше Gradle. Вызов с разрешённым доступом к кэшу и последующий прогон завершились успешно.

Selenium предупредил `Unable to find CDP implementation matching 159`. SLF4J сообщил об отсутствии провайдера логирования. Оба предупреждения не повлияли на результат прогона. Тест зависит от внешнего `github.com`, где возможен HTTP 429. Стабильность повторных запусков и запуск в чистом checkout в этой фазе не проверялись.

## Фаза 1 — TestBase и воспроизводимость

**Статус:** выполнена в ветке `homework1`. Пользователь подтвердил включение Gradle Wrapper в коммит фазы.

В [build.gradle](../../build.gradle) закреплён Java toolchain 21. Gradle передаёт в тестовую JVM только явно заданные `baseUrl`, `browser`, `browserSize` и `headless`. [TestBase](../../src/test/java/tests/TestBase.java) настраивает Selenide перед каждым тестом и закрывает WebDriver после каждого теста. По умолчанию используются `https://github.com`, Chrome, `1366x768` и запуск с видимым окном.

Wrapper обновлён задачей `wrapper --gradle-version 9.0.0 --distribution-type bin --gradle-distribution-sha256-sum 8fad3d78296ca518113f3d29016617c7f9367dc005f932bd9d93bf45ba46072b`. Все четыре файла побайтно совпали с Wrapper из временного проекта, где `gradlew.bat --version` скачал дистрибутив в пустой кэш и успешно запустил Gradle 9.0.0. SHA-256 JAR также совпал с официальным. [Официальные суммы Gradle](https://gradle.org/release-checksums/).

| Команда или проверка | Фактический результат |
| --- | --- |
| `gradlew.bat --console=plain test --info` | `BUILD SUCCESSFUL`. В тестовой JVM четыре свойства отсутствовали, Selenide применил значения по умолчанию. |
| `gradlew.bat --console=plain test --info -DbaseUrl=https://www.github.com -Dbrowser=chrome -DbrowserSize=1280x800 -Dheadless=true` | `BUILD SUCCESSFUL`. Все четыре значения подтверждены в тестовой JVM и конфигурации Selenide. |
| Контролируемое падение с `-DbrowserSize=1281x801`, `-Dheadless=true`, Chrome и `https://github.com` | Один тест упал на намеренно неверном ожидаемом тексте. Gradle завершился с кодом 1. |
| Проверка жизненного цикла | Временная диагностика подтвердила активную сессию до `closeWebDriver()` и отсутствие сессии после него как при успехе, так и при падении. |
| Финальные прогоны `gradlew.bat --console=plain test --rerun-tasks` и `gradlew.bat --console=plain test` с четырьмя `-D` из строки выше | Оба успешны с Wrapper проекта после восстановления проверки `QA.GURU` и удаления временной диагностики. |

## Фаза 2 — Ещё два теста

**Статус:** выполнена в ветке `homework1`.

До реализации проверены два сценария в реальном интерфейсе GitHub. Запрос `user:octocat Hello-World in:name` вернул ссылку на `octocat/Hello-World`, по которой открылась страница репозитория. Запрос `stars:<0` в категории репозиториев показал заголовок «Your search did not match any repositories». Поиск с `repo:octocat/Hello-World` при ручной проверке открыл выдачу Issues, поэтому для позитивного сценария выбран поиск по владельцу и имени.

Оба сценария добавлены в [SearchTests.java](../../src/test/java/tests/SearchTests.java). Проверки используют адрес конкретного репозитория и видимый заголовок пустой выдачи. Позиция, количество результатов и число звёзд не проверяются.

| Команда | Chrome с окном | Chrome с `-Dheadless=true` |
| --- | --- | --- |
| `gradlew.bat --console=plain test --tests SearchTests.successfulSearchTest` | Успех | Успех |
| `gradlew.bat --console=plain test --tests SearchTests.opensRepositoryFromSearchResults` | Успех | Успех |
| `gradlew.bat --console=plain test --tests SearchTests.showsEmptyRepositorySearchResults` | Успех | Успех |
| `gradlew.bat --console=plain test` | Успех, 8 с | Успех, 9 с |

До финальных прогонов исправлены ошибка компиляции из-за неверного метода проверки URL и ошибка поиска текста пустой выдачи. Сохранённая страница подтвердила наличие сообщения в заголовке `h3`. После перехода на проверку видимого заголовка с точным текстом все восемь прогонов завершились с `BUILD SUCCESSFUL`. Проверки выполнены локально на Windows и зависят от доступности GitHub.

## Фаза 3 — Page Object

**Статус:** выполнена в ветке `homework1`.

До реализации согласованы fluent API, приватные поля `final SelenideElement` и проверки в методах `should…`. [SearchPage](../../src/test/java/pages/SearchPage.java) открывает форму и выполняет поиск. [SearchResultsPage](../../src/test/java/pages/SearchResultsPage.java) проверяет выдачу и открывает репозиторий. [RepositoryPage](../../src/test/java/pages/RepositoryPage.java) проверяет URL после перехода. Тесты и базовый класс перенесены в пакет `tests`.

По сравнению с коммитом `0ca1963` сохранены запросы, локаторы, условия и порядок действий и проверок всех трёх сценариев. Настройка Selenide и закрытие WebDriver сохранены.

| Команда | Фактический результат на Windows |
| --- | --- |
| `gradlew.bat --console=plain test --rerun-tasks` | `BUILD SUCCESSFUL in 10s`. В JUnit XML 3 теста, 0 падений, 0 ошибок, 0 пропусков. |
| `gradlew.bat --console=plain test --rerun-tasks -Dheadless=true` | `BUILD SUCCESSFUL in 8s`. В JUnit XML 3 теста, 0 падений, 0 ошибок, 0 пропусков. |

## Фаза 4 — Allure-отчёты

**Статус:** выполнена в ветке `homework1`. Проверено локально на Windows с Java 21, Node.js 24.11.0 и Chrome headless.

JVM-адаптеры `allure-jupiter` и `allure-selenide` закреплены на версии 3.1.1. Отчёт Gradle подтвердил их разрешение вместе с JUnit Jupiter 6.1.3 и Selenide 7.18.2. Адаптеры пишут результаты в `build/allure-results`, Gradle очищает этот каталог перед каждым фактическим запуском задачи `test`. В Page Object используются именованные `Allure.step` без AspectJ. `AllureSelenide` прикладывает скриншот и HTML страницы при падении проверки Selenide.

Для HTML согласован Allure Report 3.34.1. Закреплённый npm-пакет запускается через `npx`, поскольку Node.js уже доступен и глобальная установка CLI не нужна. Версия и параметры `generate`, `open` и `serve` проверены через установленный CLI. [Документация адаптера JUnit Jupiter](https://allurereport.org/docs/junit-jupiter/). [Пакет Allure Report 3](https://www.npmjs.com/package/allure/v/3.34.1).

Команды для локального прогона и просмотра на Windows:

```powershell
.\gradlew.bat --console=plain test --rerun-tasks '-Dheadless=true'
npx.cmd --yes allure@3.34.1 generate build/allure-results --output build/allure-report --clean
npx.cmd --yes allure@3.34.1 serve --host 127.0.0.1 build/allure-report
```

| Проверка | Фактический результат |
| --- | --- |
| Успешный прогон и HTML | Три теста прошли. В браузере видны сводка и шаги. CLI 3.34.1 записал `index.html` в корень указанного каталога. Попытка обслуживать подкаталог `awesome` завершилась ошибкой пути, запуск из корня отчёта сработал. |
| Контролируемое падение `--tests tests.SearchTests.successfulSearchTest` | Gradle завершился с кодом 1 из-за намеренно неверного ожидаемого текста. Из одного результата создан отдельный отчёт `build/allure-report-failure`. В браузере проверены причина, упавший шаг, вложения Screenshot (PNG) и Page source (HTML). |
| Очистка и финальный прогон | Проверка `QA.GURU` восстановлена. Три теста прошли, шаги присутствуют. Файлы результатов и вложений предыдущих прогонов отсутствуют в `build/allure-results`. Итоговый HTML пересобран. |

## Фаза 5 — GitHub Actions

**Статус:** выполнена. Workflow проверен локально на Windows и в GitHub Actions в форке `arcadehero/getting-started-java`. Диагностические изменения внесены только во временные копии и отдельные проверочные ветки.

Согласованы запуск на push в `homework1` и `codex/ci-check-*`, событие `pull_request` и ручной запуск с `baseUrl` и `browserSize`. [Workflow](../../.github/workflows/ui-tests.yml) использует GitHub-hosted `ubuntu-22.04`, Corretto 21, Node.js 24.11.0, Allure CLI 3.34.1 и Chrome headless. Chrome и ChromeDriver версии 153.0.8010.52 скачиваются из Chrome for Testing и передаются тестовой JVM по явным путям. CDP 153 поддерживается Selenium 4.49.0. Actions checkout, setup-java, setup-node и upload-artifact закреплены по SHA коммитов официальных тегов. Права токена ограничены `contents: read`, checkout не сохраняет credentials. [Chrome for Testing](https://developer.chrome.com/docs/automation-and-testing/chrome-for-testing). [Selenium 4.49](https://www.selenium.dev/documentation/release_notes/#selenium-449).

В workflow компиляция вынесена в `testClasses`. После запуска тестов наличие JUnit XML и Allure result JSON проверяется отдельно. При наличии результатов формируется HTML, при падении assertion сохраняется код ошибки Gradle. JUnit XML, результаты Allure с вложениями и HTML предусмотрены как отдельные артефакты. Публикация через GitHub Pages в согласованный вариант не входит.

| Локальная проверка | Фактический результат |
| --- | --- |
| `actionlint 1.7.12 .github/workflows/ui-tests.yml` и `bash -n` для многострочных команд | Ошибок нет. Публичные ссылки на Linux-архивы Chrome и ChromeDriver доступны. |
| `gradlew.bat --console=plain testClasses`, затем `test` с теми же `-D`, что в workflow | Код 0, три теста прошли. Команды workflow обнаружили JUnit XML и Allure JSON и сгенерировали HTML. Chrome и ChromeDriver 153.0.8010.52 дополнительно подтверждены по данным активной WebDriver-сессии. |
| Контролируемое падение assertion после успешной компиляции | Код 1, два теста прошли и один упал. JUnit XML, Allure results и HTML созданы. В результатах присутствуют PNG и HTML страницы. |
| Ошибка компиляции и отдельная проверка guard без результатов | `testClasses` завершился с кодом 1. Тесты не запускались, JUnit XML и Allure results отсутствуют. Команда проверки пустых результатов отдельно вернула код 1. |

### Проверка на GitHub-hosted runner

Первый push зарегистрировал workflow. [Первый запуск](https://github.com/arcadehero/getting-started-java/actions/runs/50066007150) остановился на проверке версии Chrome. Linux-бинарник дописывал пробел в конце строки `--version`, и сравнение его отвергало. Коммит `dfa5866` исправил сравнение. Тесты Bash подтвердили принятие версии с пробелом и без него и отклонение другой версии.

| Запуск | Результат |
| --- | --- |
| [Push в homework1](https://github.com/arcadehero/getting-started-java/actions/runs/50066395408) | `success`. В скачанных архивах три успешных теста, JUnit XML, результаты Allure и HTML. |
| [Контролируемое падение assertion](https://github.com/arcadehero/getting-started-java/actions/runs/50066396449) | `failure` на шаге тестов. Скачаны все три артефакта. JUnit XML показал три теста и одно падение. Результат Allure содержит ожидаемую причину, упавший шаг, PNG и HTML страницы. |
| [Контролируемая ошибка компиляции](https://github.com/arcadehero/getting-started-java/actions/runs/50066395384) | `failure` на шаге `Compile tests`. Тесты и генерация отчёта пропущены, артефактов нет. |
| [Ручной запуск через GitHub API](https://github.com/arcadehero/getting-started-java/actions/runs/50066504544) | `success`, три успешных теста и все три артефакта. В журнале подтверждён переопределённый `browserSize=1280x800`. |

Workflow зарегистрирован и доступен через `workflow_dispatch` на ветке `homework1`. Кнопка Run workflow в веб-интерфейсе отдельно не проверялась. Удаление обеих диагностических веток после проверки подтверждено командой `git ls-remote --heads`. [События GitHub Actions](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_dispatch).

## Фаза 6 — Telegram-уведомления

**Статус:** выполнена 18 декабря 2026 года. Проверены локальные сценарии и одна реальная отправка из GitHub Actions.

GitHub Actions уведомляет после push или ручного запуска из `homework1` при успехе, сбое тестов и сбое компиляции или подготовки. PR, диагностические ветки и отменённые запуски исключены условием шага. `TELEGRAM_BOT_TOKEN` и `TELEGRAM_CHAT_ID` передаются из GitHub Actions Secrets только шагу уведомления. При отсутствии любого из них или при ошибке запроса скрипт выводит предупреждение. Исходный результат CI сохраняется.

[Скрипт уведомления](../../scripts/notify_telegram.py) читает Gradle JUnit XML из `build/test-results/test`. Он считает каждый `testcase` один раз, включая вложенные suites, и относит `failure` и `error` к Failed. Отсутствующий, битый и пустой XML дают отдельные сообщения. Ошибка до тестов показывает, что тесты не запускались. Telegram получает проект, CI, ветку, короткий SHA, статус, статистику и ссылку на запуск. Клиент проверяет HTTP-статус, `ok=true` и совпадение текста в ответе `sendMessage`, с тайм-аутом 10 секунд. В журнал выводится только статус отправки. [Telegram Bot API](https://core.telegram.org/bots/api#sendmessage).

| Локальная проверка | Фактический результат |
| --- | --- |
| `python -B -W error::ResourceWarning -m unittest discover -s scripts -v` | Девять тестов прошли. Проверены XML-фикстуры, несколько и вложенные suites, `failure`, `error`, `skipped`, пустой, отсутствующий и битый XML, ошибка до тестов, секреты, HTTP 500, `ok=false`, неверный JSON, тайм-аут и подтверждение текста через loopback mock HTTP. |
| Разбор файла Gradle `TEST-tests.SearchTests.xml` | 3 успешных теста, 0 падений, 0 пропусков. |
| CLI без secrets и `actionlint 1.7.12 .github/workflows/ui-tests.yml` | CLI завершился с кодом 0 и безопасным предупреждением. Ошибок workflow нет. |

В [запуске GitHub Actions](https://github.com/arcadehero/getting-started-java/actions/runs/50233668942) для коммита `7ea4574` шаги `Run UI tests` и `Notify Telegram` завершились успешно. Telegram API вернул `ok=true` и тот же текст, который сформировал скрипт. Журнал подтвердил результат строкой `Telegram notification sent and message text verified.` Выполнена одна согласованная отправка. Коммит плана помечен `[skip ci]`, чтобы его push не отправил второе уведомление.

## Фаза 7 — Jenkins Pipeline

**Статус:** Pipeline и сценарии CI проверены на [Jenkins QA.Guru](https://jenkins.qa.guru/job/anitcenkov-homework1-ui-tests/) для `homework1`. Telegram проверен локально через mock HTTP. Отправка из Jenkins оставлена выключенной по выбору пользователя.

В интерфейсе [Jenkins QA.Guru](https://jenkins.qa.guru/) проверена доступность агентов с метками `java-jdk21-chrome`, `js-node24-chrome` и `python-python314-chrome`. [Jenkinsfile](../../Jenkinsfile) выполняет компиляцию и UI-тесты на Java-агенте. Jenkins передаёт `baseUrl` и `browserSize` в Gradle, обрабатывает JUnit XML и сохраняет результаты Allure с вложениями. HTML генерируется через Allure CLI 3.34.1 на Node.js-агенте. Итоговый FAILURE выставляется при ненулевом коде тестов, ошибке компиляции или отсутствии результатов.

Уведомление Jenkins переиспользует скрипт фазы 6. Параметр `notifyTelegram` выключен по умолчанию. Для отправки нужны Secret text Credentials `TELEGRAM_BOT_TOKEN` и `TELEGRAM_CHAT_ID`. Реальная отправка из Jenkins не проводилась.

Локально `GroovyClassLoader.parseClass` на Groovy 4.0.27 разобрал Jenkinsfile. Десять тестов `python -B -W error::ResourceWarning -m unittest discover -s scripts -v` прошли, включая Jenkins-уведомление через mock HTTP.

| Реальная проверка | Результат |
| --- | --- |
| [Сборка №1](https://jenkins.qa.guru/job/anitcenkov-homework1-ui-tests/1/) | Jenkins опубликовал JUnit и HTML. На первом запуске параметры не попали в shell. Явная передача с резервными значениями добавлена в `eeb3c14`. |
| [Сборка №2](https://jenkins.qa.guru/job/anitcenkov-homework1-ui-tests/2/) | Параметры дошли до Gradle. Chrome и ChromeDriver 153.0.8010.52 установились, но три случая завершились `SessionNotCreatedException`. JUnit XML, Allure results и HTML заархивированы, сборка получила FAILURE. |
| [Replay №3](https://jenkins.qa.guru/job/anitcenkov-homework1-ui-tests/3/) | Добавлен неверный ожидаемый текст, но браузер завершился до assertion. Артефакты сохранены, проверка самого assertion остаётся открытой. |
| [Replay №4](https://jenkins.qa.guru/job/anitcenkov-homework1-ui-tests/4/) | Намеренная ошибка компиляции. Jenkins завершился с FAILURE до тестов, отчёты и артефакты отсутствуют. |
| [Replay №5](https://jenkins.qa.guru/job/anitcenkov-homework1-ui-tests/5/) | Gradle завершился без запуска тестов из-за диагностического `-x test`. Проверка отсутствия результатов выставила FAILURE. Отчёты и артефакты отсутствуют. |
| [Диагностика Chrome №6](https://jenkins.qa.guru/job/anitcenkov-homework1-ui-tests/6/console) | Chrome запущен напрямую на `about:blank` и сообщил `Running as root without --no-sandbox is not supported`. Дальнейший UI-прогон требует другого агента либо согласованной настройки для этого Pipeline. |
| [Сборка №7](https://jenkins.qa.guru/job/anitcenkov-homework1-ui-tests/7/) | SUCCESS. Все три UI-теста прошли. Jenkins опубликовал JUnit и заархивировал Allure results и HTML. |
| [Replay №8](https://jenkins.qa.guru/job/anitcenkov-homework1-ui-tests/8/) | FAILURE. Два теста прошли, один упал на ожидаемом assertion. В Allure JSON подтверждены причина, failed step, PNG и HTML страницы. Готовый `index.html` присутствует в архиве. |

По согласованию с пользователем `a29f61b` добавил временный launcher с `--no-sandbox` для Chrome при выполнении от root только в этом Jenkins Pipeline. На таком агенте браузер работает без своей песочницы. В остальных окружениях сохраняется стандартный способ запуска.

Все реальные сборки запускались с выключенным Telegram. Диагностические изменения делались через Replay и в Git не попали.

## Финальное mini-review

**Статус:** выполнено 18 декабря 2026 года. Проверена опубликованная `homework1` на коммите `a0f1dc5` в отдельном чистом клоне на Windows, с пустыми кэшами Gradle и npm.

| Проверка | Фактический результат |
| --- | --- |
| `gradlew.bat --console=plain testClasses` | Wrapper скачал Gradle 9.0.0, компиляция успешна. |
| `gradlew.bat --console=plain test -Dheadless=true` | В JUnit XML 3 теста, 0 падений, 0 ошибок и 0 пропусков. В Allure JSON у сценариев 3, 4 и 3 шага. |
| `npx.cmd --yes allure@3.34.1 generate build/allure-results --output build/allure-report --clean` | Создан `build/allure-report/index.html`. |
| `python -B -W error::ResourceWarning -m unittest discover -s scripts -v` | 10 тестов прошли. HTTP-ошибка, отклонение API и тайм-аут проверены через mock. Git после прогона чистый. |

В текущем дереве и коммитах домашнего задания сгенерированных файлов не обнаружено. В унаследованной истории есть 26 путей со старыми результатами сборки. Они удалены из дерева в исходном коммите `09be4d9`. Поиск распространённых форматов секретов по истории Git совпадений не дал. Это проверка по шаблонам, а не полный аудит. Рабочие копии `AGENTS.md` и `docs/homework.md` оставлены вне коммита.

В реальном GitHub Actions ранее проверены успешный прогон, падение теста с артефактами, ошибка компиляции и одна успешная отправка Telegram. В реальном Jenkins дополнительно проверено отсутствие результатов с итогом FAILURE. В этом mini-review сверены статусы и доступность артефактов GitHub через API. Реальную ошибку Telegram API проверяли только через mock, реальная отправка из Jenkins оставлена выключенной. Новых серверных запусков и уведомлений для mini-review не инициировали.

### Что сдавать

Репозиторий и ветка — [arcadehero/getting-started-java, homework1](https://github.com/arcadehero/getting-started-java/tree/homework1).

| Фаза | Коммиты |
| --- | --- |
| 0. Baseline | `5f075aa` |
| 1. Wrapper и TestBase | `2206e98`, `c4c4300` |
| 2. Два сценария | `0ca1963` |
| 3. Page Object | `b44c79a` |
| 4. Allure | `8858428` |
| 5. GitHub Actions | `192780e`, `dfa5866`, `efbb3f9` |
| 6. Telegram | `7ea4574`, `cf12e7a` |
| 7. Jenkins | `a718028`, `eeb3c14`, `5023f12`, `a29f61b`, `a0f1dc5` |

- GitHub Actions — [успех](https://github.com/arcadehero/getting-started-java/actions/runs/50067050417), [контролируемое падение](https://github.com/arcadehero/getting-started-java/actions/runs/50066396449), [ошибка компиляции](https://github.com/arcadehero/getting-started-java/actions/runs/50066395384), [ручной запуск](https://github.com/arcadehero/getting-started-java/actions/runs/50066504544).
- Jenkins — [успех](https://jenkins.qa.guru/job/anitcenkov-homework1-ui-tests/7/), [контролируемое падение](https://jenkins.qa.guru/job/anitcenkov-homework1-ui-tests/8/), [ошибка компиляции](https://jenkins.qa.guru/job/anitcenkov-homework1-ui-tests/4/), [нет результатов](https://jenkins.qa.guru/job/anitcenkov-homework1-ui-tests/5/).
- Allure — скачиваемый артефакт `allure-report` в [успешном запуске GitHub Actions](https://github.com/arcadehero/getting-started-java/actions/runs/50067050417) и [HTML-отчёт Jenkins с диагностикой падения](https://jenkins.qa.guru/job/anitcenkov-homework1-ui-tests/8/artifact/build/allure-report/).

Пример Telegram-сообщения, восстановленный по формату скрипта и [подтверждённому запуску](https://github.com/arcadehero/getting-started-java/actions/runs/50233668942).

```text
arcadehero/getting-started-java | GitHub Actions
homework1 @ 7ea4574
Status: Success
Passed: 3 | Failed: 0 | Skipped: 0
https://github.com/arcadehero/getting-started-java/actions/runs/50233668942
```

### Ретроспектива

- AI предположил, что вывод `chrome --version` заканчивается номером версии. Первый Linux-прогон показал хвостовой пробел и остановился до тестов. Проверка сравнения с фактическим выводом Linux-бинарника и строкой с пробелом поймала бы ошибку до push.
- AI предположил, что в первом запуске Jenkins параметры из Jenkinsfile уже экспортированы в shell. Журнал показал пустые значения `-DbaseUrl` и `-DbrowserSize`. Проверка первого запуска свежей задачи с выводом эффективных аргументов выявила бы проблему сразу после checkout.
- На агенте Jenkins проверка `chrome --version` прошла, но WebDriver не смог создать сессию. Минимальный headless-запуск `about:blank` показал ограничение sandbox для root. Такой запуск полезнее проверки версии для диагностики готовности браузера.
