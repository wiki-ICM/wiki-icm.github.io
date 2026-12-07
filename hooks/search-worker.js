/* Loaded before the Material worker so our listener runs before its handler. */
(() => {
  const normalize = (value) => value.toLowerCase().normalize("NFD")
    .replace(/(\p{Script=Latin})\p{M}+/gu, "$1").normalize("NFC");

  // Material initializes Lunr before receiving its first message.
  self.addEventListener("message", () => {
    const builder = self.lunr.Builder.prototype;
    const add = builder.add;
    builder.add = function (...args) {
      const tokenize = this.tokenizer;
      // Fold the tokens, not the original strings or their highlight offsets.
      this.tokenizer = (...input) => tokenize.apply(this, input)
        .map((token) => token.update(normalize));
      try {
        return add.apply(this, args);
      } finally {
        this.tokenizer = tokenize;
      }
    };
  }, { once: true });

  self.addEventListener("message", ({ data: message }) => {
    // Material's QUERY message: normalize before wildcard and query processing.
    if (message.type === 2) {
      message.data = normalize(message.data);
    }
  });
})();
