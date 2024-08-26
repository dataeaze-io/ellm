class DzUiComponent {
    constructor() {
      if (this.constructor === DzUiComponent) {
        throw new Error("Abstract classes can't be instantiated.");
      }
    }
  
    transform(response) {
      throw new Error("Not implemented");
    }
  }
  
  export default DzUiComponent;
  