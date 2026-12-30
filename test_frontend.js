// Run with: node test_frontend.js
const assert = require('node:assert/strict');
const listeners = {};
const cardFront = { setAttribute(name, value) { this[name] = value; } };
const cardBack = { setAttribute(name, value) { this[name] = value; } };
const awarenessCard = {
  open: false,
  querySelector: (selector) => selector === '[data-card-front]' ? cardFront : cardBack,
  addEventListener(name, callback) { if (name === 'toggle') this.onToggle = callback; },
};
const message = { value: 'Hi', maxLength: 5000, addEventListener: (name, cb) => { listeners.input = cb; } };
const counter = { textContent: '' };
const radarCaption = { textContent: '' };
const radarPreview = { textContent: '' };
const hintNames = ['urgency', 'money', 'secret', 'link'];
const hints = hintNames.map((name) => ({
  getAttribute: () => name,
  active: false,
  classList: {},
}));
// Bind each mock classList to its own hint.
hints.forEach((hint) => { hint.classList.toggle = (_name, active) => { hint.active = active; }; });
const decision = { value: 'pending', addEventListener: (name, cb) => { listeners.change = cb; } };
const warning = { required: false };
const reviewForm = { querySelector: (selector) => selector.includes('select') ? decision : warning };
const reportText = { textContent: '<script>safe</script> Urgent: pay today', replaceChildren(fragment) { this.children = fragment.children; } };
const secondReport = { textContent: 'OTP needed', replaceChildren(fragment) { this.children = fragment.children; } };
const fields = { password: { id: 'password', type: 'password' }, confirm_password: { id: 'confirm_password', type: 'password' } };
const toggles = Object.keys(fields).map((id) => ({
  hidden: true,
  attributes: { 'aria-controls': id, 'aria-pressed': 'false' },
  getAttribute(name) { return this.attributes[name]; },
  setAttribute(name, value) { this.attributes[name] = value; },
  addEventListener(name, cb) { if (name === 'click') this.click = cb; },
}));
const scanBeam = { addEventListener(name, cb) { if (name === 'animationiteration') this.iterate = cb; } };
const scanMessage = { replaceChildren(...nodes) { this.children = nodes; } };
const scanExplanation = { textContent: '' };
const scanVerdict = { textContent: '' };
const scanControls = { hidden: true };
const scanStatus = { textContent: '' };
const scanPause = { hidden: false, setAttribute(name, value) { this[name] = value; }, addEventListener(_name, cb) { this.click = cb; } };
const scanNext = { addEventListener(_name, cb) { this.click = cb; } };
const scanElements = {'.scan-beam': scanBeam, '.scan-message': scanMessage, '.scan-explanation': scanExplanation, '.scan-verdict': scanVerdict, '.scan-controls': scanControls, '.scan-pause': scanPause, '.scan-next': scanNext, '.scan-status': scanStatus};
const scanClasses = new Set();
const scanCard = { querySelector(selector) { return scanElements[selector]; }, classList: {
  add(name) { scanClasses.add(name); }, remove(name) { scanClasses.delete(name); },
  toggle(name, state) { if (state) scanClasses.add(name); else scanClasses.delete(name); },
} };
const reducedMotion = { matches: false, addEventListener(_name, cb) { this.change = cb; } };
global.window = { matchMedia: () => reducedMotion };
global.document = {
  documentElement: { classList: { add: () => {} } },
  addEventListener: (name, cb) => { if (name === 'DOMContentLoaded') cb(); },
  querySelector: (selector) => selector === '.scan-card' ? scanCard : selector === '#message' ? message : selector === '#message-counter' ? counter : selector === '#radar-caption' ? radarCaption : selector === '#radar-preview' ? radarPreview : null,
  querySelectorAll: (selector) => selector === '.password-toggle' ? toggles : selector === '[data-hint]' ? hints : selector === '[data-awareness-card]' ? [awarenessCard] : selector === '.message-text' ? [reportText, secondReport] : [reviewForm],
  getElementById: (id) => fields[id],
  createDocumentFragment: () => ({ children: [], append(node) { this.children.push(node); } }),
  createTextNode: (value) => ({ type: 'text', textContent: value }),
  createElement: (tag) => ({ type: tag, textContent: '' }),
};
require('./public/static/app.js');
assert.equal(scanControls.hidden, false);
scanBeam.iterate({ animationName: 'scan-beam' });
assert.match(scanMessage.children.map(node => node.textContent).join(''), /exam result/);
assert.equal(scanMessage.children.filter(node => node.className && node.className.includes('scan-flag')).length, 3);
assert.match(scanExplanation.textContent, /OTP/);
scanPause.click();
assert.equal(scanPause['aria-pressed'], 'true');
assert.equal(scanPause.textContent, 'Play');
const pausedExample = scanExplanation.textContent;
scanBeam.iterate({ animationName: 'scan-beam' });
assert.equal(scanExplanation.textContent, pausedExample);
scanNext.click();
assert.match(scanMessage.children.map(node => node.textContent).join(''), /internship/);
assert.equal(scanStatus.textContent, 'Example 3 of 5');
scanPause.click();
assert.equal(scanPause['aria-pressed'], 'false');
reducedMotion.matches = true;
reducedMotion.change();
assert.equal(scanPause.hidden, true);
const reducedExample = scanExplanation.textContent;
scanBeam.iterate({ animationName: 'scan-beam' });
assert.equal(scanExplanation.textContent, reducedExample);
scanNext.click();
assert.match(scanMessage.children.map(node => node.textContent).join(''), /password/);
assert.equal(reportText.children.map((node) => node.textContent).join(''), reportText.textContent);
assert.deepEqual(reportText.children.filter((node) => node.type === 'mark').map((node) => node.textContent), ['Urgent', 'pay', 'today']);
assert.equal(reportText.children[0].textContent, '<script>safe</script> ');
assert.deepEqual(secondReport.children.filter((node) => node.type === 'mark').map((node) => node.textContent), ['OTP']);
assert.equal(cardFront['aria-hidden'], 'false');
assert.equal(cardBack['aria-hidden'], 'true');
awarenessCard.open = true;
awarenessCard.onToggle();
assert.equal(cardFront['aria-hidden'], 'true');
assert.equal(cardBack['aria-hidden'], 'false');
awarenessCard.open = false;
awarenessCard.onToggle();
assert.equal(cardFront['aria-hidden'], 'false');
assert.equal(cardBack['aria-hidden'], 'true');
assert.equal(toggles[0].hidden, false);
toggles[0].click();
assert.equal(fields.password.type, 'text');
assert.equal(fields.confirm_password.type, 'password');
assert.equal(toggles[0].attributes['aria-pressed'], 'true');
assert.equal(toggles[0].attributes['aria-label'], 'Hide password');
toggles[0].click();
assert.equal(fields.password.type, 'password');
assert.equal(toggles[0].attributes['aria-pressed'], 'false');
assert.equal(toggles[0].attributes['aria-label'], 'Show password');
toggles[1].click();
assert.equal(fields.confirm_password.type, 'text');
assert.equal(counter.textContent, '2 / 5000 characters');
message.value = 'Hello';
listeners.input();
assert.equal(counter.textContent, '5 / 5000 characters');
message.value = 'Urgent: pay a fee today';
listeners.input();
assert.equal(radarCaption.textContent, '2 possible signs · not a verdict');
assert.equal(radarPreview.textContent, 'Urgent: pay a fee today');
assert.deepEqual(hints.map((hint) => hint.active), [true, true, false, false]);
function expectHints(text, expected) {
  message.value = text;
  listeners.input();
  assert.deepEqual(hints.map((hint) => hint.active), expected, text);
}
// Examples based on job, scholarship and tuition scam warning signs.
expectHints('paid soon, internship', [true, true, false, false]);
expectHints('PAY your internship registration fee immediately', [true, true, false, false]);
expectHints('Scholarship expires tomorrow. Send your bank details.', [true, true, true, false]);
expectHints('Your account is suspended: share the one-time password', [true, false, true, false]);
expectHints('Buy gift cards and send the PIN', [false, true, true, false]);
expectHints('Deposit ₹500 and open the attachment', [false, true, false, true]);
expectHints('Visit bit.ly/example or www.example.com', [false, false, false, true]);
expectHints('Classes begin tomorrow', [true, false, false, false]);
// Avoid accidental matches inside common unrelated words.
expectHints('Coffee and display at the campaign meeting', [false, false, false, false]);
expectHints('An internship opportunity for students', [false, false, false, false]);
message.value = '<script>example</script>';
listeners.input();
assert.equal(radarPreview.textContent, '<script>example</script>');
message.value = '';
listeners.input();
assert.equal(radarCaption.textContent, 'Look for warning signs.');
assert.equal(radarPreview.textContent, 'Your message preview appears here as you type.');
assert.deepEqual(hints.map((hint) => hint.active), [false, false, false, false]);
assert.equal(warning.required, false);
decision.value = 'fraudulent';
listeners.change();
assert.equal(warning.required, true);
decision.value = 'genuine';
listeners.change();
assert.equal(warning.required, false);
console.log('JavaScript interactions passed.');
