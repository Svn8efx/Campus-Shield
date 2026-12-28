// Run with: node test_frontend.js
const assert = require('node:assert/strict');
const listeners = {};
const message = { value: 'Hi', maxLength: 5000, addEventListener: (name, cb) => { listeners.input = cb; } };
const counter = { textContent: '' };
const decision = { value: 'pending', addEventListener: (name, cb) => { listeners.change = cb; } };
const warning = { required: false };
const reviewForm = { querySelector: (selector) => selector.includes('select') ? decision : warning };
const fields = { password: { type: 'password' }, confirm_password: { type: 'password' } };
const toggles = Object.keys(fields).map((id) => ({
  hidden: true,
  attributes: { 'aria-controls': id, 'aria-pressed': 'false' },
  getAttribute(name) { return this.attributes[name]; },
  setAttribute(name, value) { this.attributes[name] = value; },
  addEventListener(name, cb) { if (name === 'click') this.click = cb; },
}));
global.document = {
  documentElement: { classList: { add: () => {} } },
  addEventListener: (name, cb) => { if (name === 'DOMContentLoaded') cb(); },
  querySelector: (selector) => selector === '#message' ? message : selector === '#message-counter' ? counter : null,
  querySelectorAll: (selector) => selector === '.password-toggle' ? toggles : [reviewForm],
  getElementById: (id) => fields[id],
};
require('./public/static/app.js');
assert.equal(toggles[0].hidden, false);
toggles[0].click();
assert.equal(fields.password.type, 'text');
assert.equal(fields.confirm_password.type, 'password');
assert.equal(toggles[0].attributes['aria-pressed'], 'true');
assert.equal(toggles[0].textContent, 'Hide password');
toggles[0].click();
assert.equal(fields.password.type, 'password');
assert.equal(toggles[0].attributes['aria-pressed'], 'false');
assert.equal(toggles[0].textContent, 'Show password');
toggles[1].click();
assert.equal(fields.confirm_password.type, 'text');
assert.equal(counter.textContent, '2 / 5000 characters');
message.value = 'Hello';
listeners.input();
assert.equal(counter.textContent, '5 / 5000 characters');
assert.equal(warning.required, false);
decision.value = 'fraudulent';
listeners.change();
assert.equal(warning.required, true);
decision.value = 'genuine';
listeners.change();
assert.equal(warning.required, false);
console.log('JavaScript interactions passed.');
