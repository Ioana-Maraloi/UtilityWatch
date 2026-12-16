import { AfterViewInit, Component, ElementRef, OnDestroy, ViewChild } from '@angular/core';
import type MapView from '@arcgis/core/views/MapView.js';
import { environment } from '../../../environments/environment';

interface SectorData {
  features: Array<{
    geometry: { coordinates: number[][][] };
    properties: { sector: number; name: string; area_km2: number };
  }>;
}

interface InfrastructureData {
  features: Array<{
    geometry: { coordinates: [number, number] };
    properties: {
      name: string;
      node_type: string;
      utility_type: string;
      operator: string | null;
      sector: number | null;
    };
  }>;
}

@Component({
  selector: 'app-map',
  templateUrl: './map.html',
  styleUrl: './map.scss',
})
export class Map implements AfterViewInit, OnDestroy {
  @ViewChild('mapContainer', { static: true })
  private mapContainer!: ElementRef<HTMLDivElement>;

  errorMessage = '';
  private view?: MapView;
  private clickHandle?: { remove: () => void };
  private destroyed = false;

  ngAfterViewInit(): void {
    void this.initializeMap();
  }

  private async initializeMap(): Promise<void> {
    try {
      const [ArcGISMap, Basemap, FeatureLayer, Graphic, MapViewClass, Polygon, TileLayer] =
        await Promise.all([
          import('@arcgis/core/Map.js'),
          import('@arcgis/core/Basemap.js'),
          import('@arcgis/core/layers/FeatureLayer.js'),
          import('@arcgis/core/Graphic.js'),
          import('@arcgis/core/views/MapView.js'),
          import('@arcgis/core/geometry/Polygon.js'),
          import('@arcgis/core/layers/TileLayer.js'),
        ]);

      if (this.destroyed) return;

      const apiKey = environment.arcgisApiKey.trim();
      let basemap;

      if (apiKey) {
        const esriConfig = (await import('@arcgis/core/config.js')).default;
        esriConfig.apiKey = apiKey;
        basemap = 'arcgis/topographic';
      } else {
        const topographicTiles = new TileLayer.default({
          url: 'https://services.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer',
        });
        basemap = new Basemap.default({ baseLayers: [topographicTiles] });
      }

      const map = new ArcGISMap.default({ basemap });
      const view = new MapViewClass.default({
        container: this.mapContainer.nativeElement,
        map,
        center: [26.1025, 44.4268],
        zoom: 11,
      });
      this.view = view;

      await view.when();

      const [sectors, infrastructure] = await Promise.all([
        this.loadData<SectorData>('assets/data/bucharest_sectors.geojson'),
        this.loadData<InfrastructureData>('assets/data/infrastructure_nodes.geojson'),
      ]);

      const sectorsLayer = new FeatureLayer.default({
        title: 'Sectoarele Bucureștiului',
        source: sectors.features.map((feature, index) => new Graphic.default({
          geometry: new Polygon.default({
            rings: feature.geometry.coordinates,
            spatialReference: { wkid: 4326 },
          }),
          attributes: {
            OBJECTID: index + 1,
            sector: feature.properties.sector,
            name: feature.properties.name,
            area_km2: feature.properties.area_km2,
          },
        })),
        objectIdField: 'OBJECTID',
        geometryType: 'polygon',
        spatialReference: { wkid: 4326 },
        fields: [
          { name: 'OBJECTID', type: 'oid' },
          { name: 'sector', alias: 'Sector', type: 'integer' },
          { name: 'name', alias: 'Nume', type: 'string' },
          { name: 'area_km2', alias: 'Suprafață (km²)', type: 'double' },
        ],
        renderer: {
          type: 'simple',
          symbol: {
            type: 'simple-fill',
            color: [8, 127, 112, 0.12],
            outline: { color: [6, 103, 92, 0.95], width: 2 },
          },
        },
        labelingInfo: [{
          labelExpressionInfo: { expression: '$feature.name' },
          labelPlacement: 'always-horizontal',
          symbol: {
            type: 'text',
            color: '#173f3b',
            haloColor: '#ffffff',
            haloSize: 2,
            font: { size: 12, weight: 'bold' },
          },
        }],
        outFields: ['*'],
        popupEnabled: true,
        popupTemplate: {
          title: '{name}',
          content: 'Suprafață: {area_km2} km²',
        },
      });

      const infrastructureLayer = new FeatureLayer.default({
        title: 'Infrastructură',
        source: infrastructure.features.map((feature, index) => new Graphic.default({
          geometry: {
            type: 'point',
            longitude: feature.geometry.coordinates[0],
            latitude: feature.geometry.coordinates[1],
            spatialReference: { wkid: 4326 },
          },
          attributes: {
            OBJECTID: index + 1,
            name: feature.properties.name,
            node_type: feature.properties.node_type,
            utility_type: feature.properties.utility_type,
            operator: feature.properties.operator ?? 'Nespecificat',
            sector: feature.properties.sector ?? 'Nespecificat',
          },
        })),
        objectIdField: 'OBJECTID',
        geometryType: 'point',
        spatialReference: { wkid: 4326 },
        fields: [
          { name: 'OBJECTID', type: 'oid' },
          { name: 'name', alias: 'Nume', type: 'string' },
          { name: 'node_type', alias: 'Tip infrastructură', type: 'string' },
          { name: 'utility_type', alias: 'Utilitate', type: 'string' },
          { name: 'operator', alias: 'Operator', type: 'string' },
          { name: 'sector', alias: 'Sector', type: 'string' },
        ],
        renderer: {
          type: 'unique-value',
          field: 'utility_type',
          uniqueValueInfos: [
            { value: 'electricity', label: 'Electricitate', symbol: this.marker('#e3972a') },
            { value: 'heating', label: 'Termoficare', symbol: this.marker('#c54e46') },
            { value: 'water', label: 'Apă', symbol: this.marker('#2d84be') },
          ],
        },
        outFields: ['*'],
        popupEnabled: true,
        popupTemplate: {
          title: '{name}',
          content: 'Utilitate: {utility_type}<br>Tip: {node_type}<br>Sector: {sector}<br>Operator: {operator}',
        },
      });

      map.addMany([sectorsLayer, infrastructureLayer]);
      await Promise.all([sectorsLayer.when(), infrastructureLayer.when()]);

      // Hit-test the point layer explicitly so point clicks always show its popup.
      view.popupEnabled = true;
      this.clickHandle = view.on('click', async (event) => {
        const infrastructureResult = await view.hitTest(event, { include: infrastructureLayer });
        const infrastructureHit = infrastructureResult.results.find((item) => item.type === 'graphic');

        if (infrastructureHit?.type === 'graphic') {
          await view.openPopup({ features: [infrastructureHit.graphic], location: event.mapPoint });
          return;
        }

        const sectorResult = await view.hitTest(event, { include: sectorsLayer });
        const sectorHit = sectorResult.results.find((item) => item.type === 'graphic');

        if (sectorHit?.type === 'graphic') {
          await view.openPopup({ features: [sectorHit.graphic], location: event.mapPoint });
        } else {
          view.closePopup();
        }
      });
    } catch (error) {
      if (this.destroyed) return;

      console.error('Unable to load the Bucharest map layers.', error);
      this.errorMessage = 'Harta nu a putut fi încărcată. Verifică conexiunea și reîncarcă pagina.';
    }
  }

  private async loadData<T>(path: string): Promise<T> {
    const response = await fetch(path);
    if (!response.ok) {
      throw new Error(`Could not load ${path}: ${response.status}`);
    }
    return response.json() as Promise<T>;
  }

  private marker(color: string) {
    return {
      type: 'simple-marker' as const,
      style: 'circle' as const,
      color,
      size: 10,
      outline: { color: '#ffffff', width: 1.5 },
    };
  }

  ngOnDestroy(): void {
    this.destroyed = true;
    this.clickHandle?.remove();
    this.view?.destroy();
  }
}
