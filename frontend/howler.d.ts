declare module 'howler' {
  export class Howl {
    [key: string]: any;
    constructor(options?: any);
    play(spriteOrId?: string | number): number;
    playing(id?: number): boolean;
    pause(id?: number): this;
    stop(id?: number): this;
    mute(muted?: boolean, id?: number): this;
    volume(volume?: number, id?: number): any;
    fade(from: number, to: number, duration: number, id?: number): this;
    state(): string;
    on(event: string, fn: Function): this;
  }
  export const Howler: any;
}
