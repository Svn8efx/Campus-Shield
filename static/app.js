// Small interface helpers. The server validates every form too.
document.addEventListener('DOMContentLoaded', () => {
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
