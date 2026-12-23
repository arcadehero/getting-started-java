pipeline {
    agent none

    options {
        skipDefaultCheckout()
        disableConcurrentBuilds()
        timeout(time: 20, unit: 'MINUTES')
    }

    parameters {
        string(name: 'baseUrl', defaultValue: 'https://github.com', description: 'Target base URL')
        string(name: 'browserSize', defaultValue: '1366x768', description: 'Chrome window size')
        booleanParam(name: 'notifyTelegram', defaultValue: false, description: 'Notify Telegram for a trusted homework1 build')
    }

    environment {
        CHROME_VERSION = '153.0.8010.52'
        ALLURE_VERSION = '3.34.1'
    }

    stages {
        stage('Compile and run UI tests') {
            agent { label 'java-jdk21-chrome' }
            steps {
                dir("java-${env.BUILD_NUMBER}") {
                    script {
                        def revision = checkout scm
                        env.CI_COMMIT = revision.GIT_COMMIT
                        env.CI_BRANCH = env.BRANCH_NAME ?: revision.GIT_BRANCH
                        env.CI_TEST_OUTCOME = 'skipped'
                        if (params.notifyTelegram && (env.CI_BRANCH in ['homework1', 'origin/homework1'])) {
                            stash name: 'telegram-script', includes: 'scripts/notify_telegram.py'
                        }
                        def compileExit = sh(returnStatus: true, script: './gradlew --console=plain testClasses')
                        env.CI_COMPILE_OUTCOME = compileExit == 0 ? 'success' : 'failure'
                        if (compileExit != 0) {
                            error("Test compilation failed (exit ${compileExit}).")
                        }

                        sh label: 'Prepare Chrome and ChromeDriver', script: '''
                            mkdir -p .chrome-for-testing
                            for package in chrome chromedriver; do
                                archive="$package-linux64.zip"
                                curl -fsSL "https://storage.googleapis.com/chrome-for-testing-public/$CHROME_VERSION/linux64/$archive" \
                                    -o ".chrome-for-testing/$archive"
                                unzip -q ".chrome-for-testing/$archive" -d .chrome-for-testing
                            done
                            chrome_info="$(.chrome-for-testing/chrome-linux64/chrome --version)"
                            driver_info="$(.chrome-for-testing/chromedriver-linux64/chromedriver --version)"
                            printf '%s\n' "$chrome_info" "$driver_info"
                            case "$chrome_info " in
                                "Google Chrome for Testing $CHROME_VERSION "*) ;;
                                *) exit 1 ;;
                            esac
                            case "$driver_info " in
                                "ChromeDriver $CHROME_VERSION "*) ;;
                                *) exit 1 ;;
                            esac
                        '''
                        withEnv(["TEST_BASE_URL=${params.baseUrl ?: 'https://github.com'}",
                                 "TEST_BROWSER_SIZE=${params.browserSize ?: '1366x768'}"]) {
                            env.TEST_EXIT = sh(returnStatus: true, script: '''
                            chrome="$PWD/.chrome-for-testing/chrome-linux64/chrome"
                            if [ "$(id -u)" -eq 0 ]; then
                                launcher="$chrome-jenkins"
                                printf '%s\n' '#!/bin/sh' 'exec "$(dirname "$0")/chrome" --no-sandbox "$@"' > "$launcher"
                                chmod +x "$launcher"
                                chrome="$launcher"
                                echo 'Chrome sandbox disabled for the root Jenkins agent.'
                            fi
                            ./gradlew --console=plain test \
                                "-DbaseUrl=$TEST_BASE_URL" "-DbrowserSize=$TEST_BROWSER_SIZE" \
                                -Dbrowser=chrome -Dheadless=true \
                                "-Dselenide.browserBinary=$chrome" \
                                "-Dwebdriver.chrome.driver=$PWD/.chrome-for-testing/chromedriver-linux64/chromedriver"
                            ''').toString()
                        }
                        env.CI_TEST_OUTCOME = env.TEST_EXIT == '0' ? 'success' : 'failure'

                        if (sh(returnStatus: true, script: 'ls build/allure-results/*-result.json >/dev/null 2>&1') == 0) {
                            env.HAS_ALLURE_RESULTS = 'true'
                            archiveArtifacts artifacts: 'build/allure-results/**'
                            stash name: 'allure-results', includes: 'build/allure-results/**'
                        }
                        if (sh(returnStatus: true, script: 'ls build/test-results/test/TEST-*.xml >/dev/null 2>&1') == 0) {
                            archiveArtifacts artifacts: 'build/test-results/test/TEST-*.xml'
                            if (params.notifyTelegram && (env.CI_BRANCH in ['homework1', 'origin/homework1'])) {
                                stash name: 'telegram-junit', includes: 'build/test-results/test/TEST-*.xml'
                                env.HAS_TELEGRAM_JUNIT = 'true'
                            }
                            def results = junit testResults: 'build/test-results/test/TEST-*.xml',
                                skipMarkingBuildUnstable: true, skipPublishingChecks: true
                            env.JUNIT_TOTAL = results.totalCount.toString()
                            env.JUNIT_FAILURES = results.failCount.toString()
                        }
                    }
                }
            }
            post {
                cleanup {
                    dir("java-${env.BUILD_NUMBER}") { deleteDir() }
                }
            }
        }

        stage('Generate Allure report') {
            when {
                beforeAgent true
                environment name: 'HAS_ALLURE_RESULTS', value: 'true'
            }
            agent { label 'js-node24-chrome' }
            steps {
                dir("allure-${env.BUILD_NUMBER}") {
                    unstash 'allure-results'
                    sh '''
                        npx --yes "allure@$ALLURE_VERSION" generate build/allure-results --output build/allure-report --clean
                        test -s build/allure-report/index.html
                    '''
                    archiveArtifacts artifacts: 'build/allure-report/**'
                }
            }
            post {
                cleanup {
                    dir("allure-${env.BUILD_NUMBER}") { deleteDir() }
                }
            }
        }

        stage('Check test status') {
            steps {
                script {
                    if (env.TEST_EXIT != '0') {
                        error("UI test task failed (exit ${env.TEST_EXIT}).")
                    }
                    if (!env.JUNIT_TOTAL?.toInteger() || env.HAS_ALLURE_RESULTS != 'true') {
                        error('Expected JUnit test cases and Allure results from the UI test run.')
                    }
                    if (env.JUNIT_FAILURES != '0') {
                        env.CI_TEST_OUTCOME = 'failure'
                        error('JUnit reported failed UI tests.')
                    }
                }
            }
        }
    }

    post {
        cleanup {
            script {
                if (currentBuild.currentResult != 'ABORTED' && params.notifyTelegram &&
                        (env.CI_BRANCH in ['homework1', 'origin/homework1'])) {
                    catchError(buildResult: 'SUCCESS', catchInterruptions: false,
                            message: 'Telegram notification could not run.') {
                        node('python-python314-chrome') {
                            dir("notify-${env.BUILD_NUMBER}") {
                                try {
                                    unstash 'telegram-script'
                                    if (env.HAS_TELEGRAM_JUNIT == 'true') {
                                        unstash 'telegram-junit'
                                    }
                                    withEnv(['CI_PROVIDER=Jenkins', "CI_JOB_STATUS=${currentBuild.currentResult.toLowerCase()}"]) {
                                        withCredentials([
                                            string(credentialsId: 'TELEGRAM_BOT_TOKEN', variable: 'TELEGRAM_BOT_TOKEN'),
                                            string(credentialsId: 'TELEGRAM_CHAT_ID', variable: 'TELEGRAM_CHAT_ID')
                                        ]) {
                                            sh 'set +x; python3 scripts/notify_telegram.py'
                                        }
                                    }
                                } finally {
                                    deleteDir()
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
