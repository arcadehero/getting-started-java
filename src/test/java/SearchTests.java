import org.junit.jupiter.api.Test;

import static com.codeborne.selenide.Condition.exactText;
import static com.codeborne.selenide.Condition.text;
import static com.codeborne.selenide.Condition.visible;
import static com.codeborne.selenide.Selenide.$;
import static com.codeborne.selenide.Selenide.$$;
import static com.codeborne.selenide.Selenide.open;
import static com.codeborne.selenide.Selenide.webdriver;
import static com.codeborne.selenide.WebDriverConditions.urlContaining;

public class SearchTests extends TestBase {
    @Test
    void successfulSearchTest() {
        open("/search");
        $("[aria-label='Search GitHub']").setValue("qa.guru").pressEnter();
        $("[data-testid='results-list']").shouldHave(text("QA.GURU"));
    }

    @Test
    void opensRepositoryFromSearchResults() {
        open("/search");
        $("[aria-label='Search GitHub']").setValue("user:octocat Hello-World in:name").pressEnter();
        $("[data-testid='results-list'] a[href='/octocat/Hello-World']")
                .shouldBe(visible).click();
        webdriver().shouldHave(urlContaining("/octocat/Hello-World"));
    }

    @Test
    void showsEmptyRepositorySearchResults() {
        open("/search");
        $("[aria-label='Search GitHub']").setValue("stars:<0").pressEnter();
        $$("h3").filterBy(visible)
                .findBy(exactText("Your search did not match any repositories"))
                .shouldBe(visible);
    }
}
