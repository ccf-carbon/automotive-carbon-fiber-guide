const search = document.querySelector('#guide-search [role="search"]');
const input = document.getElementById('guide-query');
const status = document.getElementById('guide-count');
const topics = Array.from(document.querySelectorAll('.topic-section'), section => ({
    section,
    cards: Array.from(section.querySelectorAll('.guide-card'), card => ({
        card,
        text: card.textContent.toLowerCase(),
    })),
}));
const topicNav = document.querySelector('.topic-navigation');

function filterGuides() {
    const query = input.value.trim().toLowerCase();
    const terms = query.split(/\s+/);
    let matches = 0;

    for (const { section, cards } of topics) {
        const visible = cards.filter(({ card, text }) => {
            card.hidden = !terms.every(term => text.includes(term));
            return !card.hidden;
        });
        matches += visible.length;
        section.hidden = !visible.length;
    }

    topicNav.hidden = Boolean(query);
    status.textContent = query ? (matches === 1 ? '1 guide found' : `${matches} guides found`) : '';
}

function focusSearch() {
    if (location.hash === '#guide-search') input.focus();
}

search.hidden = false;
input.addEventListener('input', filterGuides);
window.addEventListener('hashchange', focusSearch);
window.addEventListener('pageshow', () => {
    filterGuides();
    focusSearch();
});
document.querySelector('.ccf-tools a[href="#guide-search"]').addEventListener('click', () => {
    requestAnimationFrame(focusSearch);
});
