export const cn = (...classes) => {
  return classes.filter(Boolean).join(' ');
};

export const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
