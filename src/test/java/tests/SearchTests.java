package tests;

import org.junit.jupiter.api.Test;
import pages.SearchPage;

public class SearchTests extends TestBase {
    private final SearchPage searchPage = new SearchPage();

    @Test
    void successfulSearchTest() {
        searchPage.open()
                .searchFor("qa.guru")
                .shouldHaveResult("QA.GURU");
    }

    @Test
    void opensRepositoryFromSearchResults() {
        searchPage.open()
                .searchFor("user:octocat Hello-World in:name")
                .openHelloWorldRepository()
                .shouldHavePath("/octocat/Hello-World");
    }

    @Test
    void showsEmptyRepositorySearchResults() {
        searchPage.open()
                .searchFor("stars:<0")
                .shouldBeEmpty();
    }
}
