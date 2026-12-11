(() => {
  const accordion = document.querySelector('[data-accordion]');
  if (!accordion) return;

  const items = [...accordion.querySelectorAll('.accordion-item')];

  items.forEach((item) => {
    const trigger = item.querySelector('[data-accordion-trigger]');
    if (!trigger) return;

    trigger.addEventListener('click', () => {
      const shouldOpen = !item.classList.contains('is-open');

      items.forEach((candidate) => {
        candidate.classList.remove('is-open');
        const candidateTrigger = candidate.querySelector('[data-accordion-trigger]');
        candidateTrigger?.setAttribute('aria-expanded', 'false');
      });

      if (shouldOpen) {
        item.classList.add('is-open');
        trigger.setAttribute('aria-expanded', 'true');
      }
    });
  });
})();
