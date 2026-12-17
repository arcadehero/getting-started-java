package tests;

import com.codeborne.selenide.Configuration;
import com.codeborne.selenide.logevents.SelenideLogger;
import io.qameta.allure.selenide.AllureSelenide;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;

import static com.codeborne.selenide.Selenide.closeWebDriver;

public abstract class TestBase {
    @BeforeEach
    void setUp() {
        Configuration.baseUrl = System.getProperty("baseUrl", "https://github.com");
        Configuration.browser = System.getProperty("browser", "chrome");
        Configuration.browserSize = System.getProperty("browserSize", "1366x768");
        Configuration.headless = Boolean.getBoolean("headless");
        SelenideLogger.addListener("AllureSelenide", new AllureSelenide().includeSelenideSteps(false));
    }

    @AfterEach
    void tearDown() {
        try {
            closeWebDriver();
        } finally {
            SelenideLogger.removeListener("AllureSelenide");
        }
    }
}
