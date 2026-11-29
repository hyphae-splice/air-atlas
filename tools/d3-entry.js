// Only the d3 modules the page uses (zoom, selection, transition, scales, shapes, geo, colour, interpolation, arrays).
import 'd3-transition';
export {zoom, zoomIdentity, zoomTransform} from 'd3-zoom';
export {scaleLinear, scaleBand} from 'd3-scale';
export {max, min} from 'd3-array';
export {select, selectAll, pointer} from 'd3-selection';
export {rgb, color, hsl, lab} from 'd3-color';
export {line, area, stack} from 'd3-shape';
export {geoPath, geoAzimuthalEqualArea} from 'd3-geo';
export {interpolateLab, interpolate} from 'd3-interpolate';
