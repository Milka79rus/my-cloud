/** Форматирование значений для отображения. */

/** Размер в байтах -> «1,5 МБ». */
export function formatSize(bytes) {
  const value = Number(bytes) || 0;
  if (value === 0) return '0 Б';

  const units = ['Б', 'КБ', 'МБ', 'ГБ', 'ТБ'];
  let index = 0;
  let size = value;

  while (size >= 1024 && index < units.length - 1) {
    size /= 1024;
    index += 1;
  }

  const rounded = index === 0 ? size : Math.round(size * 10) / 10;
  return `${rounded.toString().replace('.', ',')} ${units[index]}`;
}

/** ISO-дата -> «12.11.2026, 17:34». */
export function formatDate(iso) {
  if (!iso) return '—';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '—';

  const pad = (n) => String(n).padStart(2, '0');
  return `${pad(date.getDate())}.${pad(date.getMonth() + 1)}.${date.getFullYear()}, `
    + `${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

/** Склонение существительного: 1 файл, 2 файла, 5 файлов. */
export function plural(count, one, few, many) {
  const value = Math.abs(count) % 100;
  const last = value % 10;
  if (value > 10 && value < 20) return many;
  if (last > 1 && last < 5) return few;
  if (last === 1) return one;
  return many;
}
