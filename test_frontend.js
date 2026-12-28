// Run with: node test_frontend.js
const assert = require('node:assert/strict');
const listeners = {};
const message = { value: 'Hi', maxLength: 5000, addEventListener: (name, cb) => { listeners.input = cb; } };
const counter = { textContent: '' };
const decision = { value: 'pending', addEventListener: (name, cb) => { listeners.change = cb; } };
const warning = { required: false };
const reviewForm = { querySelector: (selector) => selector.includes('select') ? decision : warning };
global.document = {
  documentElement: { classList: { add: () => {} } },
  addEventListener: (name, cb) => { if (name === 'DOMContentLoaded') cb(); },
  querySelector: (selector) => selector === '#message' ? message : selector === '#message-counter' ? counter : null,
  querySelectorAll: () => [reviewForm],
};
require('./public/static/app.js');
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
