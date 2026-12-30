// The mobile menu keeps navigation compact. Without JavaScript, links remain visible.
document.documentElement.classList.add('js-enabled');

// Small interface helpers. The server validates every form too.
document.addEventListener('DOMContentLoaded', () => {
  // The cards use native details/summary, so they still work without JavaScript.
  document.querySelectorAll('[data-awareness-card]').forEach((card) => {
    const front = card.querySelector('[data-card-front]');
    const back = card.querySelector('[data-card-back]');
    if (!front || !back) return;
    const updateFaces = () => {
      front.setAttribute('aria-hidden', String(card.open));
      back.setAttribute('aria-hidden', String(!card.open));
    };
    card.addEventListener('toggle', updateFaces);
    updateFaces();
  });
  document.querySelectorAll('.password-toggle').forEach((button) => {
    const field = document.getElementById(button.getAttribute('aria-controls'));
    if (!field || field.type !== 'password') return;
    button.hidden = false;
    button.addEventListener('click', () => {
      const show = field.type === 'password';
      field.type = show ? 'text' : 'password';
      button.setAttribute('aria-pressed', String(show));
      const fieldName = field.id === 'confirm_password' ? 'confirmation password' : 'password';
      button.setAttribute('aria-label', `${show ? 'Hide' : 'Show'} ${fieldName}`);
    });
  });
  // Enhance the source choices while retaining normal radio buttons without JavaScript.
  const picker = document.querySelector('.source-picker');
  if (picker) {
    const selected = picker.querySelector('#source-selected');
    const options = picker.querySelectorAll('input[name="source"]');
    picker.open = false;
    options.forEach((option) => {
      option.addEventListener('change', () => {
        selected.textContent = option.value;
        picker.open = false;
        picker.querySelector('summary').focus();
      });
      option.addEventListener('invalid', () => { picker.open = true; });
    });
    picker.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && picker.open) {
        picker.open = false;
        picker.querySelector('summary').focus();
      }
    });
  }
  // Rotate invented examples with the existing scan animation. No user reports are used.
  const scanCard = document.querySelector('.scan-card');
  if (scanCard) {
    const examples = [
      { parts: [['Urgent!', 1], [' Your scholarship ', 0], ['expires today', 1], ['. Click here and ', 0], ['pay a fee', 1], [' to claim it.', 0]], explanation: 'Creates panic, sets a deadline, asks for money.', verdict: '3 warning signs. Check with the college first.' },
      { parts: [['Final notice!', 1], [' Your exam result is ', 0], ['locked', 1], ['. ', 0], ['Share your OTP', 1], [' to view it.', 0]], explanation: 'Uses pressure, threatens access, asks for an OTP.', verdict: 'Never share an OTP. Verify with your college.' },
      { parts: [['Get a ', 0], ['guaranteed job', 1], ['! Pay a ', 0], ['registration fee', 1], [' ', 0], ['today', 1], [' to secure your internship.', 0]], explanation: 'Promises a job, requests a fee, creates urgency.', verdict: 'Check the employer before paying any fee.' },
      { parts: [['Account suspended', 1], ['. ', 0], ['Click this link', 1], [' and enter your ', 0], ['password', 1], [' to restore access.', 0]], explanation: 'Threatens your account, pushes a link, asks for a password.', verdict: 'Never enter passwords through an unknown link.' },
      { parts: [['Act now!', 1], [' Your hostel room will be cancelled unless you ', 0], ['transfer money', 1], [' to a ', 0], ['personal UPI ID', 1], ['.', 0]], explanation: 'Creates urgency, threatens cancellation, requests a personal payment.', verdict: 'Confirm payment requests with your hostel office.' },
    ];
    const beam = scanCard.querySelector('.scan-beam');
    const text = scanCard.querySelector('.scan-message');
    const explanation = scanCard.querySelector('.scan-explanation');
    const verdict = scanCard.querySelector('.scan-verdict');
    const controls = scanCard.querySelector('.scan-controls');
    const pause = scanCard.querySelector('.scan-pause');
    const next = scanCard.querySelector('.scan-next');
    const status = scanCard.querySelector('.scan-status');
    const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
    let index = 0;
    let paused = false;
    const showNext = (manual) => {
      index = (index + 1) % examples.length;
      const example = examples[index];
      let flag = 0;
      const nodes = example.parts.map(([part, warning]) => {
        if (!warning) return document.createTextNode(part);
        const span = document.createElement('span');
        span.className = `scan-flag flag-${['one', 'two', 'three'][flag++]}`;
        span.textContent = part;
        return span;
      });
      text.replaceChildren(...nodes);
      explanation.textContent = example.explanation;
      verdict.textContent = example.verdict;
      if (manual) {
        status.textContent = `Example ${index + 1} of ${examples.length}`;
        // Restart the scan and highlights together after a manual change.
        scanCard.classList.add('is-restarting');
        void scanCard.offsetWidth;
        scanCard.classList.remove('is-restarting');
      }
    };
    controls.hidden = false;
    const updateMotion = () => { pause.hidden = motion.matches; };
    updateMotion();
    if (motion.addEventListener) motion.addEventListener('change', updateMotion);
    beam.addEventListener('animationiteration', (event) => {
      if (event.animationName === 'scan-beam' && !paused && !motion.matches) showNext(false);
    });
    next.addEventListener('click', () => showNext(true));
    pause.addEventListener('click', () => {
      paused = !paused;
      scanCard.classList.toggle('is-paused', paused);
      pause.textContent = paused ? 'Play' : 'Pause';
      pause.setAttribute('aria-pressed', String(paused));
    });
  }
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
  // Simple local keyword hints, not a phishing verdict or a replacement for review.
  const hintRules = {
    urgency: /\b(?:urgent(?:ly)?|today|tonight|tomorrow|soon|immediate(?:ly)?|asap|deadline|expir(?:e|es|ed|ing|y)|suspend(?:ed|sion)?|blocked?|deactivat(?:e|ed|ion)|limited[\s-]+time|last[\s-]+chance|act[\s-]+now|right[\s-]+away|within\s+\d+\s+(?:minutes?|hours?|days?)|turant|jaldi|aaj)\b/i,
    money: /\b(?:pay(?:ment|ments|ing|able)?|paid|fees?|money|upi|bank[\s-]+transfer|wire[\s-]+transfer|transfer\s+(?:money|funds)|gift[\s-]+cards?|crypto(?:currency)?|bitcoin|deposits?|refunds?|scholarships?|tuition|stipends?|certification|training[\s-]+charge|registration[\s-]+charge|account[\s-]+number|credit[\s-]+card|debit[\s-]+card|paise|paisa|rupaye)\b|₹\s*\d/i,
    secret: /\b(?:otps?|passwords?|passcodes?|passphrases?|pins?|cvv|cvc|one[\s-]*time\s+(?:password|passcode|code)|verification[\s-]+code|security[\s-]+code|recovery[\s-]+code|login[\s-]+code|bank[\s-]+details|card[\s-]+details|aadhaar|pan[\s-]+card)\b/i,
    link: /\b(?:click(?:\s+here)?|links?|https?:\/\/|www\.|bit\.ly\b|tinyurl\.com\b|(?:[a-z0-9-]+\.)+(?:com|org|net|edu|in|xyz|top|info)\b|tap\s+here|open\s+(?:the\s+)?attachment|download\s+(?:the\s+)?(?:app|file)|scan\s+(?:the\s+)?qr)\b/i,
  };

  const message = document.querySelector('#message');
  const counter = document.querySelector('#message-counter');
  if (message && counter) {
    const radarCaption = document.querySelector('#radar-caption');
    const radarPreview = document.querySelector('#radar-preview');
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

  // Mark hints with text nodes only; report text is never interpreted as HTML.
  const adminHintPattern = new RegExp(Object.values(hintRules).map((rule) => rule.source).join('|'), 'gi');
  document.querySelectorAll('.message-text').forEach((messageNode) => {
    const text = messageNode.textContent;
    const fragment = document.createDocumentFragment();
    let previous = 0;
    for (const match of text.matchAll(adminHintPattern)) {
      fragment.append(document.createTextNode(text.slice(previous, match.index)));
      const mark = document.createElement('mark');
      mark.textContent = match[0];
      fragment.append(mark);
      previous = match.index + match[0].length;
    }
    fragment.append(document.createTextNode(text.slice(previous)));
    messageNode.replaceChildren(fragment);
  });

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
