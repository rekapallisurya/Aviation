declare module 'react-plotly.js' {
  import { Component } from 'react';
  import { PlotParams } from 'plotly.js';

  interface PlotComponentProps {
    data: any[];
    layout?: Record<string, any>;
    config?: Record<string, any>;
    className?: string;
    style?: React.CSSProperties;
    onInitialized?: (figure: any, graphDiv: HTMLElement) => void;
    onUpdate?: (figure: any, graphDiv: HTMLElement) => void;
    onRelayout?: (event: any) => void;
    onClick?: (event: any) => void;
    [key: string]: any;
  }

  const Plot: React.ComponentType<PlotComponentProps>;
  export default Plot;
}
