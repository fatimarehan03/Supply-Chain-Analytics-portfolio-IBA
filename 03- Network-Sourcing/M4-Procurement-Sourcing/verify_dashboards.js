/* Exercise the standalone dashboard's rendering and slicer handlers with Node. */
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');

for (const file of ['Procurement_Manager', 'COO', 'CEO']) {
  const html = fs.readFileSync(path.join(__dirname, '03_Dashboards', file + '.html'), 'utf8');
  const script = html.match(/<script>([\s\S]+)<\/script>/)[1];
  const elements = {};
  const make = () => ({
    value: '', textContent: '', innerHTML: '', choices: [],
    add(option) { this.choices.push(option); },
    append(el) { if (el.id) elements[el.id] = el; },
    prepend() {}
  });
  const document = {
    getElementById(id) { return elements[id] ??= make(); },
    createElement: make
  };
  vm.runInNewContext(script, {document, Option: class { constructor(text, value) {Object.assign(this, {text, value});} }});
  assert.equal(elements.scope.textContent, '10,000 PO lines');
  assert.match(elements.trend.innerHTML, /<svg/);
  assert.match(elements.exceptions.innerHTML, /<table>/);
  for (const field of ['category', 'supplier_id', 'origin', 'demand_month']) {
    const control = elements[field];
    const before = elements.cards.innerHTML;
    control.value = control.choices[1].value;
    control.onchange();
    assert.notEqual(elements.scope.textContent, '10,000 PO lines');
    assert.notEqual(elements.cards.innerHTML, before);
    elements.reset.onclick();
    assert.equal(elements.scope.textContent, '10,000 PO lines');
  }
  elements.category.value = 'invalid test value';
  elements.category.onchange();
  assert.equal(elements.scope.textContent, '0 PO lines');
  console.log(file + ': default view, four individual slicers, reset and empty selection PASS');
}
