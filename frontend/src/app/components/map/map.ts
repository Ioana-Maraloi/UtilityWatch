import { AfterViewInit, Component, ElementRef, OnDestroy, ViewChild } from '@angular/core';

@Component({
  selector: 'app-map',
  templateUrl: './map.html',
  styleUrl: './map.scss',
})
export class Map implements AfterViewInit, OnDestroy {
  @ViewChild('mapContainer', { static: true })
  private mapContainer!: ElementRef<HTMLDivElement>;

  errorMessage = '';
  private view?: import('@arcgis/core/views/MapView.js').default;
  private destroyed = false;

  ngAfterViewInit(): void {
    void this.initializeMap();
  }

  private async initializeMap(): Promise<void> {
    try {
      const [ArcGISMapModule, BasemapModule, WebTileLayerModule, MapViewModule] =
        await Promise.all([
          import('@arcgis/core/Map.js'),
          import('@arcgis/core/Basemap.js'),
          import('@arcgis/core/layers/WebTileLayer.js'),
          import('@arcgis/core/views/MapView.js'),
        ]);

      if (this.destroyed) {
        return;
      }

      const openStreetMapLayer = new WebTileLayerModule.default({
        urlTemplate: 'https://{subDomain}.tile.openstreetmap.org/{z}/{x}/{y}.png',
        subDomains: ['a', 'b', 'c'],
        copyright: '© OpenStreetMap contributors',
      });

      this.view = new MapViewModule.default({
        container: this.mapContainer.nativeElement,
        map: new ArcGISMapModule.default({
          basemap: new BasemapModule.default({
            baseLayers: [openStreetMapLayer],
          }),
        }),
        center: [26.1025, 44.4268],
        zoom: 11,
      });

      await this.view.when();
    } catch (error) {
      if (this.destroyed) {
        return;
      }

      console.error('Unable to load the Bucharest map.', error);
      this.errorMessage = 'Harta nu a putut fi încărcată. Verifică conexiunea și reîncarcă pagina.';
    }
  }

  ngOnDestroy(): void {
    this.destroyed = true;
    this.view?.destroy();
  }
}
