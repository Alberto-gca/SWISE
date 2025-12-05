/*
 * Multi-Head Sonar Example
 * Connect to an ethernet connected sonar, acquire and save pings on all heads
 * Note: Copy dll files from lib folder to output folder before running project.
 */

#include <stdio.h>
#include <string>

#include <bvt_sdk.h>

#define MAX_SONAR_HEADS  (6)

int image_num = 0;
int jet_image_num = 0;

int main( void )
{
	int ret;
	
	// Create a new BVTSonar Object
	BVTSonar son = BVTSonar_Create();
	if( son == NULL )
	{
		printf("BVTSonar_Create: failed\n");
		return 1;
	}

	// Open the live sonar
	ret = BVTSonar_Open(son, "NET", "192.168.1.45");
	if( ret != 0 )
	{
		printf("BVTSonar_Open: ret=%s\n", BVTError_GetString(ret) );
		return 1;
	}

	BVTHead son_heads[MAX_SONAR_HEADS];

    int headcount;
    BVTSonar_GetHeadCount(son, &headcount);
    printf("The sonar has %d heads.\n", headcount);


	// Get each head, and set the range
	for( int i = 0; i < headcount; i++ )
	{
		// Get the first head
		ret = BVTSonar_GetHead(son, i, &son_heads[i]);
		if( ret != 0 )
		{
            // Some sonars will return more heads than they actually have,
            // though shouldn't be the case with multiple head sonars.
            printf("BVTSonar_GetHead for head %d: ret=%s\n", i, BVTError_GetString(ret) );
            headcount = i;
            break;
		}else
        {
            // Set the range window to be 1m to 40m
            BVTHead_SetRange(son_heads[i], 1, 40);
        }
	}
	

	////////////////////////////////////////////////
	// Create a file "sonar" to save some pings to
	BVTSonar file = BVTSonar_Create();
	if( file == NULL )
	{
		printf("BVTSonar_Create: failed\n");
		return 1;
	}

	// Create the file, which "clones" the live sonar parameters to the 
	// file "sonar." 
	ret = BVTSonar_CreateFile(file, "out.son", son, "");
	if( ret != 0 )
	{
		printf("BVTSonar_CreateFile: ret=ret=%s\n", BVTError_GetString(ret) );
		return 1;
	}

	// Get each of the file heads
	BVTHead file_heads[MAX_SONAR_HEADS];
	for ( int i = 0; i < headcount; i++ )
	{
		ret = BVTSonar_GetHead(file, i, &file_heads[i]);
		if( ret != 0 )
		{
			printf("BVTSonar_GetHead: ret=%s\n", BVTError_GetString(ret) );
			return 1;
		}
	}

	////////////////////////////////////////////////
	// Now, let's go get some pings!
	for ( int ping_num = 0; ping_num < 100; ping_num++ )
	{
		//for (int head_num = 0; head_num < headcount; head_num++)
		//{
			BVTPing ping = NULL;
			BVTHead head = NULL;
			int head_num = 0;

			printf("Getting ping %d on head %d\n", ping_num, head_num);

			ret = BVTHead_GetPing (son_heads[head_num], -1, &ping );
			if( ret != 0 )
			{
				printf("BVTHead_GetPing: ret=%s\n", BVTError_GetString(ret) );
				return 1;
			}
			
			printf("Ping ready\n");

			ret = BVTHead_PutPing( file_heads[head_num], ping );
			if( ret != 0 )
			{
				printf("BVTHead_PutPing: ret=%s\n", BVTError_GetString(ret) );
				return 1;
			}

			ret = BVTSonar_GetHead(son, head_num, &head);
			if( ret != 0 )
			{
				printf("BVTSonar_GetHead: ret=%d\n", ret);
				return 1;
			}

    			BVTImageGenerator ig = BVTImageGenerator_Create();
    			BVTImageGenerator_SetHead(ig, head);

			BVTMagImage img;
			ret = BVTImageGenerator_GetImageXY(ig, ping, &img);
			if( ret != 0 )
			{
				printf("BVTImageGenerator_GetImageXY: ret=%d\n", ret);
				return 1;
			}

			printf("\n");

			/////////////////////////////////////////////////////////
	
			// Check the image height and width out
			int height;
			BVTMagImage_GetHeight(img, &height);
			printf("BVTMagImage_GetHeight: %d\n", height);
			int width;
			BVTMagImage_GetWidth(img, &width);
			printf("BVTMagImage_GetWidth: %d\n", width);
			
			//std::string name = "img_" + std::to_string(head_num) + ".pmg";
			//char name[50];
			//sprintf(name,"img_%d.pgm",image_num);
			//image_num++;
			// Save it to a PGM (PortableGreyMap)
			//ret = BVTMagImage_SavePGM(img, name);
			//printf("%s",name);
			//if( ret != 0 )
			//{
				//printf("BVTMagImage_SavePGM: ret=%d\n", ret);
				//return 1;
			//}

			/////////////////////////////////////////////////////////

			/////////////////////////////////////////////////////////
	
			// Build a color mapper
			BVTColorMapper mapper;
			mapper = BVTColorMapper_Create();
			if( mapper == NULL )
			{
				printf("BVTColorMapper_Create: failed\n");
				return 1;
			}
	
			// Load the bone colormap
			ret = BVTColorMapper_Load(mapper, "jet.cmap");
			if( ret != 0 )
			{
				printf("BVTColorMapper_Load: ret=%d\n", ret);
				return 1;
			}	

	
			// Perform the colormapping
			BVTColorImage cimg;
			ret = BVTColorMapper_MapImage(mapper, img, &cimg);
			if( ret != 0 )
			{
				printf("BVTColorMapper_MapImage: ret=%d\n", ret);
				return 1;
			}
			printf("\n");
	
			/////////////////////////////////////////////////////////
			// Check the image height and width out
			BVTColorImage_GetHeight(cimg, &height);
			printf("BVTColorImage_GetHeight: %d\n", height);
			BVTColorImage_GetWidth(cimg, &width);
			printf("BVTColorImage_GetWidth: %d\n", width);

	
			// Save it to a PPM (PortablePixMap)
			char name_jet[50];
			sprintf(name_jet,"jet_img_%d.ppm",jet_image_num);
			jet_image_num++;
			ret = BVTColorImage_SavePPM(cimg, name_jet);
			if( ret != 0 )
			{
				printf("BVTColorImage_SavePPM: ret=%d\n", ret);
				return 1;
			}

			BVTColorImage_Destroy(cimg);
			BVTMagImage_Destroy(img);
			BVTColorMapper_Destroy(mapper);
                        BVTPing_Destroy(ping);
		//}
	}


	BVTSonar_Destroy( file );  // This also closes the file properly.
	BVTSonar_Destroy( son );

	return 0;
}
