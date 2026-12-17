package pages;

import static com.codeborne.selenide.Selenide.webdriver;
import static com.codeborne.selenide.WebDriverConditions.urlContaining;
import static io.qameta.allure.Allure.step;

public class RepositoryPage {
    public RepositoryPage shouldHavePath(String expectedPath) {
        step("Check that the repository URL contains " + expectedPath, () -> {
            webdriver().shouldHave(urlContaining(expectedPath));
        });
        return this;
    }
}
