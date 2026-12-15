var cards = document.getElementsByClassName('trn-cards');

if (cards[0].childElementCount > 0) {
    let els = cards[0].children;
    initEventHandlers(els);
}

function initEventHandlers (els) {
    for (i=0; i<els.length; i++) {
        initDefaultCardDisplay(els[i]);

        let el_header =  els[i].children[0]
        el_header.addEventListener("click", clickCard);
    }
}

function initDefaultCardDisplay(el) {
    headerEl = el.children[0];
    bodyEl = el.children[1];
    bodyEl.style.display = 'none';
    headerEl.style.cursor = 'pointer';
}

function clickCard() {
    bodyEl = this.parentNode.children[1]
    if (bodyEl.style.display != 'none') {
        bodyEl.style.display = 'none'
    } else {
        bodyEl.style.display = 'block'
    }
}


