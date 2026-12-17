package pages;

import com.codeborne.selenide.Selenide;
import com.codeborne.selenide.SelenideElement;

import static com.codeborne.selenide.Selenide.$;
import static io.qameta.allure.Allure.step;

public class SearchPage {
    private final SelenideElement searchInput = $("[aria-label='Search GitHub']");

    public SearchPage open() {
        step("Open GitHub search", () -> Selenide.open("/search"));
        return this;
    }

    public SearchResultsPage searchFor(String query) {
        step("Search GitHub for " + query, () -> {
            searchInput.setValue(query).pressEnter();
        });
        return new SearchResultsPage();
    }
}
