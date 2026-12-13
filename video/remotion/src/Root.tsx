import "./estilo";
import { Composition } from "remotion";
import { Prueba } from "./Prueba";
import { Video } from "./Video";
import { TOTAL } from "./guion";
import { FPS } from "./estilo";

export const Root = () => (
  <>
    <Composition id="Video" component={Video} durationInFrames={Math.round(TOTAL * FPS)} fps={FPS} width={1920} height={1080} />
    <Composition id="Prueba" component={Prueba} durationInFrames={90} fps={30} width={1920} height={1080} />
  </>
);
