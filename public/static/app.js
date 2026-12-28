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
    const radarCaption = document.querySelector('#radar-caption');
    const radarPreview = document.querySelector('#radar-preview');
    const hintRules = {
      urgency: /urgent|today|immediately|expir/i,
      money: /pay|fee|money|upi/i,
      secret: /otp|password|\bpin\b/i,
      link: /click|link|https?:\/\//i,
    };
    const radarHints = radarCaption ? document.querySelectorAll('[data-hint]') : [];
    const updateCount = () => {
      counter.textContent = `${message.value.length} / ${message.maxLength} characters`;
      if (radarCaption) {
        if (radarPreview) radarPreview.textContent = message.value.slice(0, 160) || 'Your message preview appears here as you type.';
        let count = 0;
        radarHints.forEach((hint) => {
          const rule = hintRules[hint.getAttribute('data-hint')];
          const active = Boolean(rule && rule.test(message.value));
          hint.classList.toggle('is-active', active);
          if (active) count += 1;
        });
        radarCaption.textContent = message.value.trim() ? `${count} possible signs · not a verdict` : 'Look for warning signs.';
      }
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
