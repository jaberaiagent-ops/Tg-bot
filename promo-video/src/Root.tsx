import React from "react";
import { Composition } from "remotion";
import { Main } from "./Main";
export const Root: React.FC = () => <Composition id="Promo" component={Main} durationInFrames={1890} fps={30} width={1920} height={1080} />;
