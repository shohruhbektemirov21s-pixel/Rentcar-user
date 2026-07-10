import { resolvePushRoute } from '../navigationRef';

describe('resolvePushRoute', () => {
  it('chat yukini ChatRoom ekraniga aylantiradi', () => {
    expect(resolvePushRoute({ type: 'chat', room: 'r1' })).toEqual({
      screen: 'ChatRoom',
      params: { roomId: 'r1' },
    });
  });

  it('booking yukini BookingDetail ekraniga aylantiradi', () => {
    expect(resolvePushRoute({ type: 'booking', booking: 'b1' })).toEqual({
      screen: 'BookingDetail',
      params: { bookingId: 'b1' },
    });
  });

  it('yuk yo\'q yoki noma\'lum tur → null', () => {
    expect(resolvePushRoute(undefined)).toBeNull();
    expect(resolvePushRoute({})).toBeNull();
    expect(resolvePushRoute({ type: 'unknown', x: 1 })).toBeNull();
  });

  it('tur to\'g\'ri, lekin id yo\'q/xato tur → null (himoya)', () => {
    expect(resolvePushRoute({ type: 'chat' })).toBeNull();
    expect(resolvePushRoute({ type: 'chat', room: 42 })).toBeNull();
    expect(resolvePushRoute({ type: 'booking', booking: null })).toBeNull();
  });
});
