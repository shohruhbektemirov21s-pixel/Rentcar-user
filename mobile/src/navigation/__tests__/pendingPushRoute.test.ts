import {
  clearPendingPushRoute,
  flushPendingPushRoute,
  navigateFromPush,
  navigationRef,
} from '../navigationRef';

// `navigate` overload'lari spy tipini murakkablashtiradi — testda soddalashtiramiz.
const ref = navigationRef as unknown as {
  isReady: () => boolean;
  navigate: (name: string, params?: object) => void;
};

describe('pending push route navbati', () => {
  let isReadySpy: jest.SpyInstance;
  let navigateSpy: jest.SpyInstance;

  beforeEach(() => {
    isReadySpy = jest.spyOn(ref, 'isReady').mockReturnValue(false);
    navigateSpy = jest.spyOn(ref, 'navigate').mockImplementation(() => undefined);
  });

  afterEach(() => {
    clearPendingPushRoute();
    jest.restoreAllMocks();
  });

  it('navigator tayyor bo\'lmasa intent saqlanadi va flush\'da bajariladi', () => {
    navigateFromPush({ type: 'chat', room: 'r1' });
    expect(navigateSpy).not.toHaveBeenCalled();

    isReadySpy.mockReturnValue(true);
    flushPendingPushRoute();
    expect(navigateSpy).toHaveBeenCalledTimes(1);
    expect(navigateSpy).toHaveBeenCalledWith('ChatRoom', { roomId: 'r1' });

    // Navbat bo'shatilgan — ikkinchi flush hech narsa qilmaydi.
    navigateSpy.mockClear();
    flushPendingPushRoute();
    expect(navigateSpy).not.toHaveBeenCalled();
  });

  it('navigator hali tayyor bo\'lmasa flush intentni yo\'qotmaydi', () => {
    navigateFromPush({ type: 'booking', booking: 'b1' });
    flushPendingPushRoute(); // hali tayyor emas
    expect(navigateSpy).not.toHaveBeenCalled();

    isReadySpy.mockReturnValue(true);
    flushPendingPushRoute();
    expect(navigateSpy).toHaveBeenCalledWith('BookingDetail', { bookingId: 'b1' });
  });

  it('clearPendingPushRoute kutayotgan intentni bekor qiladi', () => {
    navigateFromPush({ type: 'chat', room: 'r2' });
    clearPendingPushRoute();

    isReadySpy.mockReturnValue(true);
    flushPendingPushRoute();
    expect(navigateSpy).not.toHaveBeenCalled();
  });

  it('navigator tayyor bo\'lsa darhol navigatsiya qiladi (navbatsiz)', () => {
    isReadySpy.mockReturnValue(true);
    navigateFromPush({ type: 'booking', booking: 'b9' });
    expect(navigateSpy).toHaveBeenCalledWith('BookingDetail', { bookingId: 'b9' });

    // Hech narsa navbatda qolmagan.
    navigateSpy.mockClear();
    flushPendingPushRoute();
    expect(navigateSpy).not.toHaveBeenCalled();
  });

  it('yaroqsiz yuk navbatga tushmaydi', () => {
    navigateFromPush({ type: 'unknown' });
    isReadySpy.mockReturnValue(true);
    flushPendingPushRoute();
    expect(navigateSpy).not.toHaveBeenCalled();
  });

  it('yangi intent eskisining o\'rnini bosadi (faqat oxirgisi bajariladi)', () => {
    navigateFromPush({ type: 'chat', room: 'r1' });
    navigateFromPush({ type: 'booking', booking: 'b2' });

    isReadySpy.mockReturnValue(true);
    flushPendingPushRoute();
    expect(navigateSpy).toHaveBeenCalledTimes(1);
    expect(navigateSpy).toHaveBeenCalledWith('BookingDetail', { bookingId: 'b2' });
  });
});
