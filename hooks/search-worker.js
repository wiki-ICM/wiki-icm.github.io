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

  const words = (value) => value.trim().replace(/\s+/g, " ");
  let courseQuery = "";
  self.addEventListener("message", ({ data: message }) => {
    // Material's QUERY message: normalize before wildcard and query processing.
    if (message.type === 2) {
      message.data = normalize(message.data);
      courseQuery = words(message.data).replace(/^"([^"]+)"$/, "$1");
    }
  });

  const send = self.postMessage.bind(self);
  self.postMessage = (message) => {
    if (message.type === 3) {
      // Prefer exact names, then partial course names, not incidental matches
      // in the context. Keep Material's order inside each tier.
      const exactCourses = [];
      const exactPages = [];
      const matchingCourses = [];
      const others = [];
      for (const group of message.data.items) {
        const item = group[0];
        const course = item.wikiCourse;
        if (course) {
          // Keep Drive URLs intact, including their original sharing query.
          if (!item.location.startsWith("https://")) {
            item.location = item.location.split("?asignatura=", 1)[0];
          }
          if (course.names.some((name) => words(normalize(name)) === courseQuery)) {
            exactCourses.push(group);
            continue;
          }
          if (item.title.includes("<mark>")) {
            matchingCourses.push(group);
            continue;
          }
        } else {
          const page = group.find((doc) => !doc.parent);
          const title = page?.title.replace(/<[^>]*>/g, "");
          if (title && words(normalize(title)) === courseQuery) {
            exactPages.push(group);
            continue;
          }
        }
        others.push(group);
      }
      // Material's Enter shortcut uses numeric score rather than display order.
      if (exactCourses.length) {
        const best = exactCourses[0][0];
        let max = best.score;
        for (const group of message.data.items) {
          for (const item of group) max = Math.max(max, item.score);
        }
        best.score = max + 1;
      }
      message.data.items = exactCourses.concat(exactPages, matchingCourses, others);
    }
    send(message);
  };
})();
