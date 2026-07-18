import { nextPageParam } from '../pagination';

describe('nextPageParam', () => {
  it('null (oxirgi sahifa) uchun undefined qaytaradi', () => {
    expect(nextPageParam(null)).toBeUndefined();
  });

  it("oddiy next URL'dan sahifa raqamini o'qiydi", () => {
    expect(nextPageParam('https://api.example.uz/cars?page=2')).toBe(2);
  });

  it("boshqa query paramlar orasidan ham page'ni topadi", () => {
    expect(
      nextPageParam('https://api.example.uz/cars?lat=41.3&page=3&radius=5'),
    ).toBe(3);
  });

  it('nisbiy URL bilan ham ishlaydi', () => {
    expect(nextPageParam('/api/bookings?page=7')).toBe(7);
  });

  it("page parami bo'lmasa undefined qaytaradi", () => {
    expect(nextPageParam('https://api.example.uz/cars?lat=41.3')).toBeUndefined();
  });

  it("boshqa paramning qismi bo'lgan 'page'ni chalkashtirmaydi", () => {
    // per_page=20 dagi "page=20" mos kelmasligi kerak.
    expect(nextPageParam('https://api.example.uz/cars?per_page=20')).toBeUndefined();
  });

  it("nol yoki noto'g'ri qiymatlarda undefined qaytaradi", () => {
    expect(nextPageParam('https://api.example.uz/cars?page=0')).toBeUndefined();
  });
});
