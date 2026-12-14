document.addEventListener("DOMContentLoaded", () => {
    const searchInput = document.getElementById("juiceSearch");
    const filterButtons = [...document.querySelectorAll(".filter-chip")];
    const productCards = [...document.querySelectorAll(".juice-card-wrap")];
    const resultCount = document.getElementById("menuResultCount");
    const noResults = document.getElementById("noSearchResults");
    const clearButton = document.getElementById("clearFilters");
    let activeCategory = "all";

    if (!searchInput || !filterButtons.length || !productCards.length) {
        return;
    }

    const updateResults = () => {
        const query = searchInput.value.trim().toLocaleLowerCase();
        let visibleCount = 0;

        productCards.forEach((card) => {
            const matchesCategory =
                activeCategory === "all" ||
                card.dataset.category === activeCategory;
            const matchesSearch = card.dataset.search.includes(query);
            const isVisible = matchesCategory && matchesSearch;

            card.classList.toggle("d-none", !isVisible);
            visibleCount += Number(isVisible);
        });

        if (resultCount) {
            resultCount.textContent = `${visibleCount} ${visibleCount === 1 ? "juice" : "juices"} shown`;
        }
        noResults?.classList.toggle("d-none", visibleCount > 0);
    };

    filterButtons.forEach((button) => {
        button.addEventListener("click", () => {
            activeCategory = button.dataset.category;
            filterButtons.forEach((filterButton) => {
                const isActive = filterButton === button;
                filterButton.classList.toggle("is-active", isActive);
                filterButton.setAttribute("aria-pressed", String(isActive));
            });
            updateResults();
        });
    });

    searchInput.addEventListener("input", updateResults);

    clearButton?.addEventListener("click", () => {
        searchInput.value = "";
        activeCategory = "all";
        const allButton = filterButtons.find((button) => button.dataset.category === "all");
        allButton?.click();
        searchInput.focus();
    });

    document.addEventListener("keydown", (event) => {
        if (
            event.key === "/" &&
            !["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)
        ) {
            event.preventDefault();
            searchInput.focus();
            document.getElementById("menu")?.scrollIntoView({ behavior: "smooth" });
        }
    });

    updateResults();
});
