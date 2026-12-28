// The mobile menu keeps navigation compact. Without JavaScript, links remain visible.
document.documentElement.classList.add('js-enabled');

// Small interface helpers. The server validates every form too.
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.password-toggle').forEach((button) => {
    const field = document.getElementById(button.getAttribute('aria-controls'));
    if (!field || field.type !== 'password') return;
    button.hidden = false;
    button.addEventListener('click', () => {
      const show = field.type === 'password';
      field.type = show ? 'text' : 'password';
      button.setAttribute('aria-pressed', String(show));
      button.textContent = show ? 'Hide password' : 'Show password';
    });
  });
  const menuToggle = document.querySelector('.menu-toggle');
  const navigation = document.querySelector('#primary-nav');
  if (menuToggle && navigation) {
    const setMenuOpen = (open) => {
      menuToggle.setAttribute('aria-expanded', String(open));
      menuToggle.setAttribute('aria-label', open ? 'Close navigation menu' : 'Open navigation menu');
      menuToggle.querySelector('.menu-label').textContent = open ? 'Close' : 'Menu';
      navigation.classList.toggle('is-open', open);
    };
    menuToggle.addEventListener('click', () => setMenuOpen(menuToggle.getAttribute('aria-expanded') !== 'true'));
    navigation.addEventListener('click', (event) => {
      if (event.target.closest('a')) setMenuOpen(false);
    });
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && menuToggle.getAttribute('aria-expanded') === 'true') {
        setMenuOpen(false);
        menuToggle.focus();
      }
    });
    window.addEventListener('resize', () => {
      if (window.innerWidth > 767) setMenuOpen(false);
    });
  }
  const message = document.querySelector('#message');
  const counter = document.querySelector('#message-counter');
  if (message && counter) {
    const updateCount = () => {
      counter.textContent = `${message.value.length} / ${message.maxLength} characters`;
    };
    message.addEventListener('input', updateCount);
    updateCount();
  }

  document.querySelectorAll('.review-card form').forEach((form) => {
    const decision = form.querySelector('select[name="status"]');
    const warning = form.querySelector('textarea[name="alert_text"]');
    if (!decision || !warning) return;
    const updateWarning = () => {
      warning.required = decision.value === 'fraudulent';
    };
    decision.addEventListener('change', updateWarning);
    updateWarning();
  });
});
