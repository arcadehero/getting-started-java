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

## Следующая фаза

Фаза 1 — TestBase и воспроизводимость. Ожидает подтверждения.
