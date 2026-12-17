/// <reference path="./typedef.d.ts" />

/**
 * Execute the existing Python-to-JavaScript API's trusted application script. Never
 * pass user input here. Script bodies cannot be checked statically; this adapter
 * isolates the dynamic Function constructor from the typed renderer.
 * @param {string} script - Source supplied by the application, not widget data.
 * @returns {void}
 */
export const executeTrustedScript = (script) => {
  const executor = /** @type {() => void} */ (new Function(script));
  executor();
};
