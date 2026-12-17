package pages;

import static com.codeborne.selenide.Selenide.webdriver;
import static com.codeborne.selenide.WebDriverConditions.urlContaining;

public class RepositoryPage {
    public RepositoryPage shouldHavePath(String expectedPath) {
        webdriver().shouldHave(urlContaining(expectedPath));
        return this;
    }
}
