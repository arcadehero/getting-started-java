package pages;

import com.codeborne.selenide.SelenideElement;

import static com.codeborne.selenide.Condition.exactText;
import static com.codeborne.selenide.Condition.text;
import static com.codeborne.selenide.Condition.visible;
import static com.codeborne.selenide.Selenide.$;
import static com.codeborne.selenide.Selenide.$$;

public class SearchResultsPage {
    private final SelenideElement resultsList = $("[data-testid='results-list']");
    private final SelenideElement helloWorldRepositoryLink =
            $("[data-testid='results-list'] a[href='/octocat/Hello-World']");
    private final SelenideElement emptyResultsHeading = $$("h3").filterBy(visible)
            .findBy(exactText("Your search did not match any repositories"));

    public SearchResultsPage shouldHaveResult(String expectedText) {
        resultsList.shouldHave(text(expectedText));
        return this;
    }

    public RepositoryPage openHelloWorldRepository() {
        helloWorldRepositoryLink.shouldBe(visible).click();
        return new RepositoryPage();
    }

    public SearchResultsPage shouldBeEmpty() {
        emptyResultsHeading.shouldBe(visible);
        return this;
    }
}
