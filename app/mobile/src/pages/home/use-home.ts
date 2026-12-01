import { useEffect, useMemo, useRef, useSyncExternalStore } from 'react';
import Taro, { useDidHide, useDidShow } from '@tarojs/taro';
import { client } from '../../platform/taro';
import { MobileError } from '../../platform/session';
import { HomeController } from './home-controller';

export function useHome() {
  const controller = useMemo(() => new HomeController({ client }), []);
  const state = useSyncExternalStore(controller.subscribe, controller.getSnapshot, controller.getSnapshot);
  const redirecting = useRef(false), visible = useRef(false);
  useDidShow(() => { visible.current = true; redirecting.current = false; void controller.show(); });
  useDidHide(() => { visible.current = false; controller.hide(); });
  useEffect(() => () => { visible.current = false; controller.dispose(); }, [controller]);
  useEffect(() => {
    if (!visible.current || redirecting.current || client.authenticated || !(state.error instanceof MobileError)) return;
    redirecting.current = true;
    void Taro.reLaunch({ url: '/pages/login/index' }).catch(() => { redirecting.current = false; });
  }, [state]);
  return { state, controller };
}
