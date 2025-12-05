/*
 * File Sonar Example
 * Demonstrate opening a file, accessing a head, and retriving a ping.
 * The ping is then processed into an image and saved to a file.
 * Finally, a colormap is loaded and the image is colormapped.
 * Note: Copy dll files from lib folder to output folder before running project.
 */

/* Para compilar el programa usar:
arm-linux-gnueabihf-g++ last_image.cpp -L /home/jetsonrib/Desktop/SonarImaging/lib -lstdc++fs -I /home/jetsonrib/Desktop/SonarImaging/include -lbvtsdk -o get_image
*/

#include <stdio.h>
#include <string.h>
#include <cstring>
#include <experimental/filesystem>
#include <bvt_sdk.h>

int head_num = 4;

using std::string;
using std::experimental::filesystem::directory_iterator;
string File;
char directory_path[200];
char destination[200];
char img_name[50];
char new_img_name[100];
char DataFile[100];
int img_num = 0;
int img_index = 0;
int has_generator = 0;
int img2save = 0;

int main( int argc, char *argv[] )
{	
	sprintf(directory_path,"/home/perseo/Desktop/SonarFiles/head%d/", head_num);
	sprintf(destination,"/home/perseo/Desktop/SonarCaptures/head%d/", head_num);

	for (const auto &file: directory_iterator(destination)){
		//File = file.path();
		img_num++;
	}

	while(1){
		img_index = 0;
		for (const auto &file: directory_iterator(directory_path)){
			//File = file.path();
			img_index++;
		}
		//printf("%d\n",img_index);
		sprintf(DataFile,"/home/perseo/Desktop/SonarFiles/head%d/out_head_%d_%d.son", head_num, head_num, (img_index-1));

		//int length = File.length();
		//char* DataFile = new char[length + 1];
		//strcpy(DataFile, File.c_str());
		//printf("%s\n",DataFile);

		int ret;
		// Create a new BVTSonar Object
		BVTSonar son = BVTSonar_Create();
		if( son == NULL )
		{
			printf("BVTSonar_Create: failed\n");
			return 1;
		}

		// Open the sonar
 		if ( argc == 2 )
    	    strcpy( DataFile, argv[1] );

		ret = BVTSonar_Open(son, "FILE", DataFile);
		if( ret != 0 )
		{
			printf("BVTSonar_Open: ret=%d\n", ret);
			return 1;
		}

		// Make sure we have the right number of heads
		int heads = -1;
		BVTSonar_GetHeadCount(son, &heads);
		//printf("BVTSonar_GetHeadCount: %d\n", heads);


		// Get the X head
		BVTHead head = NULL;
		ret = BVTSonar_GetHead(son, head_num, &head);
		if( ret != 0 )
		{
			printf("BVTSonar_GetHead: ret=%d\n", ret);
			return 1;
		}

		// Check the ping count
		int pings = -1;
		BVTHead_GetPingCount(head, &pings);
		//printf("BVTHead_GetPingCount: %d\n", pings);

    	// Check the min and max range in this file
    	float min_range, max_range;
    	BVTHead_GetMinimumRange(head, &min_range);
    	BVTHead_GetMaximumRange(head, &max_range);
    	//printf("BVTHead_GetMinimumRange: %0.2f\n", min_range );
    	//printf("BVTHead_GetMaximumRange: %0.2f\n", max_range );

		BVTImageGenerator ig = BVTImageGenerator_Create();
    	BVTImageGenerator_SetHead(ig, head);

		ret = BVTImageGenerator_SetImageResolutionPolicy(ig, 1);
		if( ret != 0 )
		{
			printf("BVTImageGenerator_SetImageResolutionPolicy: ret=%d\n", ret);
			return 1;
		}

    		// Now, get a ping!
		BVTPing ping = NULL;
		ret = BVTHead_GetPing(head, 0, &ping);
		if( ret != 0 )
		{
			printf("BVTHead_GetPing: ret=%d\n", ret);
			return 1;
		}

		// Generate an image from the ping
		BVTMagImage img;
		ret = BVTImageGenerator_GetImageXY(ig, ping, &img);
		if( ret != 0 )
		{
			printf("BVTImageGenerator_GetImageXY: ret=%d\n", ret);
			return 1;
		}


		////////////////////////////////////////////////////////	
		sprintf(img_name,"img_%d.ppm",img_num);	
		// Save it to a PGM (PortableGreyMap)
		//ret = BVTMagImage_SavePGM(img, img_name);
		//if( ret != 0 )
		//{
		//	printf("BVTMagImage_SavePGM: ret=%d\n", ret);
		//	return 1;
		//}

		BVTColorMapper mapper;
		mapper = BVTColorMapper_Create();

		if (mapper == NULL)
		{
			printf("BVTColorMapper_Create: failed\n");
			return 1;
		}

		ret = BVTColorMapper_Load(mapper, "bone.cmap");
		if (ret != 0){
			printf("BVTColorMapper_Load: ret=%d\n", ret);
			return 1;
		}

		BVTColorImage cimg;
		ret = BVTColorMapper_MapImage(mapper, img, &cimg);
		if (ret!=0){
			printf("BVTColorMapper_MapImage: ret=%d\n",ret);
			return 1;
		}

		ret = BVTColorImage_SavePPM(cimg, img_name);
	
		sprintf(new_img_name,"/home/perseo/Desktop/SonarCaptures/head%d/img_head_%d_%d.ppm", head_num, head_num, img_num);
		rename(img_name, new_img_name);
		img_num++;



		// Clean up
		BVTColorImage_Destroy(cimg);
		BVTColorMapper_Destroy(mapper);
		BVTMagImage_Destroy(img);
		BVTPing_Destroy(ping);
		BVTSonar_Destroy(son);	
	}
return 0;
}
