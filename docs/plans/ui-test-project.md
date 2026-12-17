# Развитие учебного проекта UI-автотестов

Задание и критерии фаз описаны в [homework.md](../homework.md).

## Фаза 0 — Baseline

**Статус:** выполнена 17 декабря 2026 года в ветке `homework1`, исходный коммит `09be4d9`.

В [build.gradle](../../build.gradle) подключён JUnit Platform, Java toolchain пока не зафиксирован. Единственный [тест](../../src/test/java/SearchTests.java) открывает поиск GitHub, вводит `qa.guru` и ожидает `QA.GURU` в результатах. По истории Git, `299eca9` перевёл тест на GitHub, а `09be4d9` исключил результаты сборки из репозитория. В [.gitignore](../../.gitignore) указаны `.gradle/` и `build/`.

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

В [build.gradle](../../build.gradle) закреплён Java toolchain 21. Gradle передаёт в тестовую JVM только явно заданные `baseUrl`, `browser`, `browserSize` и `headless`. [TestBase](../../src/test/java/TestBase.java) настраивает Selenide перед каждым тестом и закрывает WebDriver после каждого теста. По умолчанию используются `https://github.com`, Chrome, `1366x768` и запуск с видимым окном.

Wrapper обновлён задачей `wrapper --gradle-version 9.0.0 --distribution-type bin --gradle-distribution-sha256-sum 8fad3d78296ca518113f3d29016617c7f9367dc005f932bd9d93bf45ba46072b`. Все четыре файла побайтно совпали с Wrapper из временного проекта, где `gradlew.bat --version` скачал дистрибутив в пустой кэш и успешно запустил Gradle 9.0.0. SHA-256 JAR также совпал с официальным. [Официальные суммы Gradle](https://gradle.org/release-checksums/).

| Команда или проверка | Фактический результат |
| --- | --- |
| `gradlew.bat --console=plain test --info` | `BUILD SUCCESSFUL`. В тестовой JVM четыре свойства отсутствовали, Selenide применил значения по умолчанию. |
| `gradlew.bat --console=plain test --info -DbaseUrl=https://www.github.com -Dbrowser=chrome -DbrowserSize=1280x800 -Dheadless=true` | `BUILD SUCCESSFUL`. Все четыре значения подтверждены в тестовой JVM и конфигурации Selenide. |
| Контролируемое падение с `-DbrowserSize=1281x801`, `-Dheadless=true`, Chrome и `https://github.com` | Один тест упал на намеренно неверном ожидаемом тексте. Gradle завершился с кодом 1. |
| Проверка жизненного цикла | Временная диагностика подтвердила активную сессию до `closeWebDriver()` и отсутствие сессии после него как при успехе, так и при падении. |
| Финальные прогоны `gradlew.bat --console=plain test --rerun-tasks` и `gradlew.bat --console=plain test` с четырьмя `-D` из строки выше | Оба успешны с Wrapper проекта после восстановления проверки `QA.GURU` и удаления временной диагностики. |

Фаза 2 ожидает подтверждения.
